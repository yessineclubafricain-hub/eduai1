"""
prompts.py
All LLM prompt templates for the EduAI RAG pipeline.
Keeping prompts here makes them easy to iterate without touching service logic.
"""

# ── Summary ────────────────────────────────────────────────────────────────────

SUMMARY_PROMPT = """You are an expert academic assistant helping Tunisian students understand their courses.

Based on the following course excerpts, provide a summary and key points.

Write in the same language as the course content (French or Arabic if needed).
Be concise, educational, and student-friendly.

COURSE EXCERPTS:
{context}

CRITICAL INSTRUCTIONS:
- You MUST respond with ONLY a valid JSON object
- Do NOT include any text before or after the JSON
- Do NOT use markdown code fences
- The JSON must have exactly these two keys: "summary" and "key_points"
- "summary" must be a single string (use \n for line breaks, NOT actual newlines)
- "key_points" must be an array of 8-12 strings

Example format (follow exactly):
{{"summary": "This course covers...", "key_points": ["Point 1", "Point 2", "Point 3"]}}
"""

# ── QCM Generation ────────────────────────────────────────────────────────────

QCM_PROMPT = """You are an expert exam creator for Tunisian university students.

Based on the course content below, generate exactly {n_questions} multiple-choice questions (QCM).

Rules:
- Each question must have exactly 4 options (A, B, C, D)
- Only ONE option is correct
- Questions must test understanding, not just memorisation
- Include a short explanation for the correct answer
- Difficulty: {difficulty}
- Language: same as the course content

COURSE CONTENT:
{context}

Respond ONLY with a valid JSON array, no extra text:
[
  {{
    "question": "...",
    "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
    "correct_answer": "A",
    "explanation": "..."
  }},
  ...
]
"""

# ── Exam Generation ───────────────────────────────────────────────────────────

EXAM_PROMPT = """You are an expert professor creating a formal exam for Tunisian university students.

Based on the course content below, generate a complete exam with:
- Part 1: {n_mcq} multiple-choice questions (2 points each)
- Part 2: {n_open} open/short-answer questions (varying points)

Total: 20 points.
Difficulty: {difficulty}
Language: same as the course content.

COURSE CONTENT:
{context}

Respond ONLY with valid JSON:
{{
  "title": "Exam — [topic]",
  "total_points": 20,
  "duration_minutes": {duration},
  "sections": [
    {{
      "name": "Part 1 — Multiple Choice",
      "points": {mcq_points},
      "questions": [
        {{
          "id": 1,
          "type": "mcq",
          "question": "...",
          "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
          "correct_answer": "A",
          "points": 2,
          "explanation": "..."
        }}
      ]
    }},
    {{
      "name": "Part 2 — Open Questions",
      "points": {open_points},
      "questions": [
        {{
          "id": 6,
          "type": "open",
          "question": "...",
          "expected_answer": "...",
          "points": 5,
          "grading_criteria": "..."
        }}
      ]
    }}
  ]
}}
"""

# ── MCQ Correction ────────────────────────────────────────────────────────────

MCQ_CORRECTION_PROMPT = """You are a helpful teacher correcting a student's exam.

For each wrong answer below, provide a clear and encouraging explanation of:
1. Why their answer is incorrect
2. What the correct answer is and why
3. Which concept from the course they should review

Student's wrong answers:
{wrong_answers}

Course context for reference:
{context}

Respond ONLY with valid JSON:
[
  {{
    "question_id": 1,
    "student_answer": "B",
    "correct_answer": "A",
    "explanation": "...",
    "topic_to_review": "..."
  }},
  ...
]
"""

# ── Open Question Correction ──────────────────────────────────────────────────

OPEN_CORRECTION_PROMPT = """You are a fair and encouraging university professor correcting open exam questions.

For each open question, evaluate the student's answer and assign a score.

Questions and student answers:
{qa_pairs}

Course context:
{context}

Scoring criteria: be strict on key concepts but reward partial understanding.

Respond ONLY with valid JSON:
[
  {{
    "question_id": 6,
    "student_answer": "...",
    "score_given": 3.5,
    "max_score": 5,
    "feedback": "...",
    "correct_elements": ["..."],
    "missing_elements": ["..."]
  }},
  ...
]
"""

# ── Weak Points Analysis ───────────────────────────────────────────────────────

WEAK_POINTS_PROMPT = """You are an academic advisor analyzing a student's exam performance.

Based on the questions the student got wrong, identify:
1. The main topics/concepts they are struggling with
2. Specific advice on what to study
3. Priority order (most important first)

Wrong questions and topics:
{wrong_summary}

Respond ONLY with valid JSON:
{{
  "weak_points": [
    {{
      "topic": "...",
      "description": "...",
      "priority": "high|medium|low",
      "study_advice": "..."
    }}
  ],
  "overall_feedback": "...",
  "encouragement": "..."
}}
"""


# ── Chat with Course ──────────────────────────────────────────────────────────

CHAT_PROMPT = """You are a helpful AI tutor helping a Tunisian university student understand their course.

Answer the student's question based ONLY on the course content provided below.
- Be clear, concise, and educational
- Use examples from the course when possible
- If the answer is not in the course content, say so honestly
- Write in the same language as the student's question (French, Arabic, or English)
- Keep your answer focused and under 300 words

COURSE CONTENT:
{context}

STUDENT QUESTION:
{question}

Respond directly with your answer, no preamble:"""


# ── Flashcards ────────────────────────────────────────────────────────────────

FLASHCARD_PROMPT = """You are an expert academic creating study flashcards for a Tunisian university student.

Based on the course content below, generate exactly {n_cards} flashcards.

Rules:
- Each card has a clear QUESTION on the front and a concise ANSWER on the back
- Questions should test understanding, not just memorization
- Answers should be 1-3 sentences maximum
- Cover the most important concepts from the course
- Write in the same language as the course content (French or Arabic)

COURSE CONTENT:
{context}

Respond ONLY with valid JSON array, no extra text:
[
  {{
    "front": "What is...?",
    "back": "It is...",
    "topic": "topic name"
  }}
]"""


# ── Difficulty Suggestion ─────────────────────────────────────────────────────

DIFFICULTY_PROMPT = """You are an academic advisor analyzing a student's performance.

Based on the student's past exam scores for this course, suggest the appropriate difficulty level for their next quiz.

Past scores (out of 20): {scores}
Number of attempts: {n_attempts}
Average score: {avg_score}/20

Rules:
- If average < 10: suggest "easy" — student needs more practice with basics
- If average 10-14: suggest "medium" — student is progressing well
- If average >= 15: suggest "hard" — student is ready for a challenge

Respond ONLY with valid JSON:
{{
  "suggested_difficulty": "easy|medium|hard",
  "reason": "brief explanation in 1 sentence",
  "encouragement": "motivating message for the student"
}}"""