"""
services/rag_service.py
Main RAG pipeline orchestrator.

This is the single entry point for all AI features.
It wires together: parser → chunker → embedder → vector_store → retriever → LLM.
"""
import re
import json
import logging
from groq import Groq

from app.rag.parser      import parser
from app.rag.chunker     import chunker
from app.rag.embedder    import embedder
from app.rag.vectorstore import vector_store
from app.rag.retriever   import retriever
from app.core.config     import settings
from app.core.prompts    import (
    SUMMARY_PROMPT,
    QCM_PROMPT,
    EXAM_PROMPT,
    MCQ_CORRECTION_PROMPT,
    OPEN_CORRECTION_PROMPT,
    WEAK_POINTS_PROMPT,
    CHAT_PROMPT,
    FLASHCARD_PROMPT,
    DIFFICULTY_PROMPT,
)

logger = logging.getLogger(__name__)

# ── Groq LLM client (free) ─────────────────────────────────────────────────────
_groq_client = Groq(api_key=settings.groq_api_key)


def _call_llm(prompt: str, temperature: float = 0.3, max_tokens: int = 4096) -> str:
    """
    Send a prompt to Groq and return the text response.
    Using low temperature for factual/structured outputs.
    """
    response = _groq_client.chat.completions.create(
        model=settings.groq_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()


def _parse_json(raw: str) -> dict | list:
    """
    Robustly parse JSON from LLM output.
    Handles: markdown fences, control characters, trailing text, empty responses.
    """
    cleaned = raw.strip()

    if not cleaned:
        raise ValueError("LLM returned an empty response")

    # Strip markdown fences
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        inner = lines[1:]
        if inner and inner[-1].strip() == "```":
            inner = inner[:-1]
        cleaned = "\n".join(inner).strip()

    # Remove invalid control characters (except \n \r \t)
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', cleaned)

    # Fix literal newlines inside JSON strings
    def fix_newlines(s):
        result = []
        in_string = False
        i = 0
        while i < len(s):
            c = s[i]
            if c == '"' and (i == 0 or s[i-1] != '\\'):
                in_string = not in_string
                result.append(c)
            elif in_string and c == '\n':
                result.append('\\n')
            elif in_string and c == '\r':
                result.append('\\r')
            else:
                result.append(c)
            i += 1
        return ''.join(result)

    cleaned = fix_newlines(cleaned)

    # Extract JSON object or array if surrounded by extra text
    for start_char, end_char in [('{', '}'), ('[', ']')]:
        start = cleaned.find(start_char)
        end   = cleaned.rfind(end_char)
        if start != -1 and end != -1 and end > start:
            candidate = cleaned[start:end+1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue

    return json.loads(cleaned)


# ══════════════════════════════════════════════════════════════════════════════
# STEP A — INGEST (called when a course is uploaded)
# ══════════════════════════════════════════════════════════════════════════════

async def ingest_course(course_id: str, file_path: str) -> dict:
    """
    Full ingestion pipeline: parse → chunk → embed → store.

    Args:
        course_id: UUID of the course (used as ChromaDB collection key).
        file_path: Path to the uploaded PDF or TXT file.

    Returns:
        { "chunk_count": int, "char_count": int }
    """
    logger.info(f"=== Ingesting course {course_id} ===")

    # 1. Parse
    logger.info("Step 1/4 — Parsing document ...")
    text = parser.parse(file_path)

    # 2. Chunk
    logger.info("Step 2/4 — Chunking text ...")
    chunks = chunker.split(text, course_id)

    # 3. Embed
    logger.info("Step 3/4 — Embedding chunks ...")
    embedded_chunks = embedder.embed_chunks(chunks)

    # 4. Store
    logger.info("Step 4/4 — Storing in ChromaDB ...")
    stored = vector_store.add_chunks(course_id, embedded_chunks)

    logger.info(f"=== Ingestion complete: {stored} chunks stored ===")
    return {"chunk_count": stored, "char_count": len(text)}


# ══════════════════════════════════════════════════════════════════════════════
# STEP B — SUMMARY & KEY POINTS
# ══════════════════════════════════════════════════════════════════════════════

async def generate_summary(course_id: str) -> dict:
    """
    Generate a structured summary and key points for a course.

    Returns:
        { "summary": str, "key_points": [str, ...] }
    """
    logger.info(f"Generating summary for course {course_id}")

    # Use full-context retrieval for summary (we want broad coverage)
    context = retriever.get_full_context(course_id, max_chunks=15)

    if not context:
        raise ValueError(f"No content found for course {course_id}. Was it ingested?")

    prompt = SUMMARY_PROMPT.format(context=context)
    raw    = _call_llm(prompt, temperature=0.4)
    result = _parse_json(raw)

    # Fallback: if LLM returned a list instead of a dict, wrap it
    if isinstance(result, list):
        result = {"summary": " ".join(str(r) for r in result), "key_points": []}

    # Ensure both keys exist
    if "summary" not in result:
        result["summary"] = ""
    if "key_points" not in result:
        result["key_points"] = []

    logger.info(f"Summary generated ({len(result.get('summary',''))} chars, "
                f"{len(result.get('key_points',[]))} key points)")
    return result


# ══════════════════════════════════════════════════════════════════════════════
# STEP C — QCM GENERATION
# ══════════════════════════════════════════════════════════════════════════════

async def generate_qcm(
    course_id: str,
    n_questions: int = 10,
    difficulty: str = "medium",
) -> list[dict]:
    """
    Generate multiple-choice questions from a course.

    Args:
        course_id:   UUID of the course.
        n_questions: Number of MCQ questions to generate.
        difficulty:  "easy" | "medium" | "hard"

    Returns:
        List of question dicts:
        [{ question, options{A,B,C,D}, correct_answer, explanation }]
    """
    logger.info(f"Generating {n_questions} MCQ for course {course_id} [{difficulty}]")

    context = retriever.get_full_context(course_id, max_chunks=12)
    prompt  = QCM_PROMPT.format(
        context=context,
        n_questions=n_questions,
        difficulty=difficulty,
    )
    raw      = _call_llm(prompt, temperature=0.5, max_tokens=6000)
    questions = _parse_json(raw)

    logger.info(f"Generated {len(questions)} MCQ questions")
    return questions


# ══════════════════════════════════════════════════════════════════════════════
# STEP D — EXAM GENERATION
# ══════════════════════════════════════════════════════════════════════════════

async def generate_exam(
    course_id: str,
    n_mcq: int = 10,
    n_open: int = 3,
    difficulty: str = "medium",
    duration: int = 90,
) -> dict:
    """
    Generate a full exam (MCQ + open questions) from a course.

    Returns:
        Exam dict with sections, questions, points, and duration.
    """
    logger.info(f"Generating exam for course {course_id} "
                f"[{n_mcq} MCQ + {n_open} open | {difficulty}]")

    mcq_points  = n_mcq * 2
    open_points = 20 - mcq_points

    context = retriever.get_full_context(course_id, max_chunks=15)
    prompt  = EXAM_PROMPT.format(
        context=context,
        n_mcq=n_mcq,
        n_open=n_open,
        difficulty=difficulty,
        duration=duration,
        mcq_points=mcq_points,
        open_points=open_points,
    )
    raw  = _call_llm(prompt, temperature=0.5, max_tokens=8000)
    exam = _parse_json(raw)

    logger.info(f"Exam generated: {exam.get('title')}")
    return exam


# ══════════════════════════════════════════════════════════════════════════════
# STEP E — CORRECTION & FEEDBACK
# ══════════════════════════════════════════════════════════════════════════════

async def correct_attempt(
    course_id: str,
    questions: list[dict],
    student_answers: list[dict],
) -> dict:
    """
    Correct a student's exam attempt and produce detailed feedback.

    Args:
        course_id:       UUID of the course (for context retrieval).
        questions:       List of question dicts from the exam.
        student_answers: List of { question_id, answer } from the student.

    Returns:
        {
            "score":          float (0–20),
            "total_points":   int,
            "per_question":   [{ question_id, correct, score_given, explanation }],
            "weak_points":    [{ topic, description, priority, study_advice }],
            "overall_feedback": str,
            "encouragement":  str,
        }
    """
    logger.info(f"Correcting attempt for course {course_id}")

    # Map question_id → question for quick lookup
    q_map = {q["id"]: q for q in questions}
    answer_map = {a["question_id"]: a["answer"] for a in student_answers}

    mcq_wrong   = []
    open_pairs  = []
    per_question = []
    total_score  = 0.0

    # ── 1. Auto-correct MCQ ────────────────────────────────────────────────────
    for q in questions:
        qid            = q["id"]
        student_answer = answer_map.get(qid, "")
        q_type         = q.get("type", "mcq")

        if q_type == "mcq":
            is_correct = student_answer.upper() == q["correct_answer"].upper()
            if is_correct:
                total_score += q.get("points", 2)
                per_question.append({
                    "question_id": qid,
                    "type": "mcq",
                    "correct": True,
                    "score_given": q.get("points", 2),
                    "max_score": q.get("points", 2),
                    "explanation": "Correct!",
                })
            else:
                mcq_wrong.append({
                    "question_id": qid,
                    "question": q["question"],
                    "student_answer": student_answer,
                    "correct_answer": q["correct_answer"],
                })
                per_question.append({
                    "question_id": qid,
                    "type": "mcq",
                    "correct": False,
                    "score_given": 0,
                    "max_score": q.get("points", 2),
                    "explanation": None,  # filled in by LLM below
                })

        elif q_type == "open":
            open_pairs.append({
                "question_id": qid,
                "question": q["question"],
                "student_answer": student_answer,
                "expected_answer": q.get("expected_answer", ""),
                "max_score": q.get("points", 5),
            })

    # ── 2. AI-correct wrong MCQ (get explanations) ────────────────────────────
    if mcq_wrong:
        wrong_questions_text = [w["question"] for w in mcq_wrong]
        context = retriever.get_context_for_questions(course_id, wrong_questions_text)

        prompt = MCQ_CORRECTION_PROMPT.format(
            wrong_answers=json.dumps(mcq_wrong, ensure_ascii=False, indent=2),
            context=context,
        )
        raw_corrections = _call_llm(prompt, temperature=0.3)
        corrections     = _parse_json(raw_corrections)

        # Merge explanations back into per_question
        corr_map = {c["question_id"]: c for c in corrections}
        for pq in per_question:
            if not pq["correct"] and pq["question_id"] in corr_map:
                pq["explanation"]    = corr_map[pq["question_id"]]["explanation"]
                pq["topic_to_review"] = corr_map[pq["question_id"]].get("topic_to_review")

    # ── 3. AI-grade open questions ─────────────────────────────────────────────
    if open_pairs:
        questions_text = [p["question"] for p in open_pairs]
        context = retriever.get_context_for_questions(course_id, questions_text)

        prompt = OPEN_CORRECTION_PROMPT.format(
            qa_pairs=json.dumps(open_pairs, ensure_ascii=False, indent=2),
            context=context,
        )
        raw_open = _call_llm(prompt, temperature=0.3, max_tokens=4000)
        open_results = _parse_json(raw_open)

        for result in open_results:
            total_score += result.get("score_given", 0)
            per_question.append({
                "question_id":       result["question_id"],
                "type":              "open",
                "correct":           result["score_given"] >= result["max_score"] * 0.7,
                "score_given":       result["score_given"],
                "max_score":         result["max_score"],
                "explanation":       result.get("feedback"),
                "correct_elements":  result.get("correct_elements", []),
                "missing_elements":  result.get("missing_elements", []),
            })

    # ── 4. Identify weak points ────────────────────────────────────────────────
    wrong_items = [pq for pq in per_question if not pq["correct"]]
    weak_points      = []
    overall_feedback = ""
    encouragement    = ""

    if wrong_items:
        wrong_summary = json.dumps(wrong_items, ensure_ascii=False, indent=2)
        prompt = WEAK_POINTS_PROMPT.format(wrong_summary=wrong_summary)
        raw_weak = _call_llm(prompt, temperature=0.4)
        weak_data = _parse_json(raw_weak)

        weak_points      = weak_data.get("weak_points", [])
        overall_feedback = weak_data.get("overall_feedback", "")
        encouragement    = weak_data.get("encouragement", "")

    # ── 5. Final score ──────────────────────────────────────────────────────────
    total_possible = sum(q.get("points", 2) for q in questions)
    score_out_of_20 = round((total_score / total_possible) * 20, 2) if total_possible else 0

    logger.info(f"Correction complete: {score_out_of_20}/20")

    return {
        "score":            score_out_of_20,
        "raw_score":        round(total_score, 2),
        "total_points":     total_possible,
        "per_question":     per_question,
        "weak_points":      weak_points,
        "overall_feedback": overall_feedback,
        "encouragement":    encouragement,
    }


# ══════════════════════════════════════════════════════════════════════════════
# CHAT WITH COURSE
# ══════════════════════════════════════════════════════════════════════════════

async def chat_with_course(
    course_id: str,
    question:  str,
    history:   list[dict] | None = None,
) -> str:
    """
    Answer a student's question about a course using RAG.

    Args:
        course_id: UUID of the course to search in.
        question:  The student's question in any language.
        history:   Optional list of { role, content } for multi-turn context.

    Returns:
        AI answer as a plain string.
    """
    logger.info(f"Chat query for course {course_id}: {question[:60]}...")

    context = retriever.get_context(course_id, question, top_k=6)

    if not context:
        return "I couldn't find relevant content in your course to answer this question. Please try rephrasing."

    prompt = CHAT_PROMPT.format(context=context, question=question)

    # Include recent chat history for multi-turn conversations
    messages = []
    if history:
        for msg in history[-6:]:  # last 3 turns (6 messages)
            messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": prompt})

    response = _groq_client.chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        temperature=0.5,
        max_tokens=1000,
    )
    return response.choices[0].message.content.strip()


# ══════════════════════════════════════════════════════════════════════════════
# FLASHCARD GENERATION
# ══════════════════════════════════════════════════════════════════════════════

async def generate_flashcards(
    course_id: str,
    n_cards:   int = 15,
) -> list[dict]:
    """
    Generate study flashcards from a course.

    Args:
        course_id: UUID of the course.
        n_cards:   Number of flashcards to generate (default 15).

    Returns:
        List of { front, back, topic } dicts.
    """
    logger.info(f"Generating {n_cards} flashcards for course {course_id}")

    context = retriever.get_full_context(course_id, max_chunks=15)
    prompt  = FLASHCARD_PROMPT.format(context=context, n_cards=n_cards)
    raw     = _call_llm(prompt, temperature=0.5, max_tokens=4000)
    cards   = _parse_json(raw)

    logger.info(f"Generated {len(cards)} flashcards")
    return cards


# ══════════════════════════════════════════════════════════════════════════════
# DIFFICULTY AUTO-ADJUSTMENT
# ══════════════════════════════════════════════════════════════════════════════

async def suggest_difficulty(
    course_id: str,
    scores:    list[float],
) -> dict:
    """
    Suggest the appropriate quiz difficulty based on past performance.

    Args:
        course_id: UUID of the course.
        scores:    List of past scores out of 20.

    Returns:
        { suggested_difficulty, reason, encouragement }
    """
    if not scores:
        return {
            "suggested_difficulty": "medium",
            "reason": "No previous attempts found — starting with medium difficulty.",
            "encouragement": "Good luck on your first attempt!",
        }

    avg_score   = round(sum(scores) / len(scores), 1)
    n_attempts  = len(scores)

    logger.info(f"Suggesting difficulty for course {course_id} — avg: {avg_score}/20 over {n_attempts} attempts")

    prompt = DIFFICULTY_PROMPT.format(
        scores     = scores,
        n_attempts = n_attempts,
        avg_score  = avg_score,
    )
    raw    = _call_llm(prompt, temperature=0.3)
    result = _parse_json(raw)

    logger.info(f"Suggested difficulty: {result.get('suggested_difficulty')}")
    return result