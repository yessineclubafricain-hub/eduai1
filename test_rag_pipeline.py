"""
test_rag_pipeline.py
Run from ANY directory:
    python test_rag_pipeline.py
"""

import sys, os
# Add the folder containing this file to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import tempfile
import uuid
from dotenv import load_dotenv
load_dotenv()

from app.rag.parser      import parser
from app.rag.chunker     import chunker
from app.rag.embedder    import embedder
from app.rag.vectorstore import vector_store
from app.rag.retriever   import retriever
from app.services.rag_service import (
    ingest_course,
    generate_summary,
    generate_qcm,
    correct_attempt,
)

SAMPLE_COURSE = """
Chapitre 1 : Les Systèmes d'Information

Un système d'information (SI) est un ensemble organisé de ressources qui permet
de collecter, stocker, traiter et distribuer de l'information. Il joue un rôle
central dans le fonctionnement des organisations modernes.

Les composants principaux d'un système d'information sont :
- Les données : les faits bruts non traités
- Le matériel : les équipements physiques (serveurs, ordinateurs)
- Le logiciel : les programmes et applications
- Les réseaux : l'infrastructure de communication
- Les personnes : les utilisateurs et administrateurs

Chapitre 2 : Les Bases de Données

Une base de données est une collection structurée d'informations ou de données
qui sont stockées électroniquement dans un système informatique.

Le Système de Gestion de Base de Données (SGBD) est le logiciel qui permet
d'interagir avec la base de données. Les SGBD les plus connus sont :
- MySQL : open source, très utilisé pour les applications web
- PostgreSQL : open source, très puissant et conforme aux standards SQL
- Oracle : commercial, utilisé dans les grandes entreprises
- SQLite : léger, intégré dans les applications mobiles

Chapitre 3 : Le Modèle Entité-Association

Le modèle Entité-Association (EA) est une technique de modélisation des données.
Il permet de représenter graphiquement les données d'un système.

Concepts fondamentaux :
- Entité : un objet du monde réel (ex: Étudiant, Cours, Professeur)
- Attribut : une propriété d'une entité (ex: nom, prénom, âge)
- Association : une relation entre deux entités
- Cardinalité : le nombre d'occurrences dans une association (1-1, 1-N, N-N)
"""


async def run_pipeline_test():
    print("\n" + "="*60)
    print("   EduAI RAG Pipeline — End-to-End Test")
    print("="*60)

    course_id = str(uuid.uuid4())
    print(f"\n✅ Course ID: {course_id}")

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt",
                                     delete=False, encoding="utf-8") as f:
        f.write(SAMPLE_COURSE)
        tmp_path = f.name
    print(f"✅ Temp file created")

    print("\n--- STEP 1: PARSE ---")
    text = parser.parse(tmp_path)
    print(f"✅ Extracted {len(text)} characters")

    print("\n--- STEP 2: CHUNK ---")
    chunks = chunker.split(text, course_id)
    print(f"✅ {len(chunks)} chunks created")

    print("\n--- STEP 3: EMBED ---")
    embedded = embedder.embed_chunks(chunks)
    print(f"✅ Embedded (dim={len(embedded[0]['embedding'])})")

    print("\n--- STEP 4: STORE (ChromaDB) ---")
    stored = vector_store.add_chunks(course_id, embedded)
    print(f"✅ {stored} chunks stored in ChromaDB")

    print("\n--- STEP 5: RETRIEVE ---")
    context = retriever.get_context(course_id, "Qu'est-ce qu'une base de données?")
    print(f"✅ Retrieved {len(context)} chars of context")
    print(f"   Preview: {context[:200]}...")

    if not os.getenv("GROQ_API_KEY"):
        print("   GROQ_API_KEY not set — skipping LLM steps.")
        print("   Add GROQ_API_KEY=your_key to a .env file to test summary/QCM/correction.")
    else:
        print("\n--- STEP 6: SUMMARY (LLM) ---")
        vector_store.delete_course(course_id)
        await ingest_course(course_id, tmp_path)
        summary = await generate_summary(course_id)
        print(f"✅ Summary: {len(summary['summary'])} chars")
        print(f"✅ Key points: {len(summary['key_points'])}")
        for kp in summary['key_points'][:3]:
            print(f"   • {kp}")

        print("\n--- STEP 7: QCM (LLM) ---")
        questions = await generate_qcm(course_id, n_questions=5, difficulty="medium")
        print(f"✅ {len(questions)} questions generated")
        print(f"   Q1: {questions[0]['question'][:80]}...")

        print("\n--- STEP 8: CORRECTION (LLM) ---")
        for i, q in enumerate(questions):
            q["id"] = i + 1
            q["type"] = "mcq"
            q["points"] = 2
        student_answers = [
            {"question_id": i+1, "answer": q["correct_answer"] if i % 2 == 0 else "B"}
            for i, q in enumerate(questions)
        ]
        result = await correct_attempt(course_id, questions, student_answers)
        print(f"✅ Score: {result['score']}/20")
        print(f"   Weak points: {len(result['weak_points'])}")

    os.unlink(tmp_path)
    vector_store.delete_course(course_id)
    print("\n✅ Cleanup done")
    print("\n" + "="*60)
    print("   Steps 1-5 passed! RAG pipeline is working.")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(run_pipeline_test())