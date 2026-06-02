import os
import psycopg2
import ollama
from groq import Groq
from dotenv import load_dotenv

# .env файлынан кілттерді оқу
load_dotenv()

# Groq клиентін қосу
GROQ_CLIENT = Groq(api_key=os.getenv("GROQ_API_KEY","REMOVED"))

# PostgreSQL базасына қосылу баптаулары
DB_CONFIG = {
    "dbname": "yerzsat",
    "user": "postgres",
    "password": "123321",
    "host": "localhost",
    "port": "5432"
}

def get_embedding(text):
    """Мәтінді Ollama арқылы 768 өлшемдіベクトルға айналдыру"""
    response = ollama.embeddings(model="nomic-embed-text", prompt=text)
    return response["embedding"]

def add_document(title, content):
    """Базаға жаңа құжатты және оның векторын сақтау"""
    embedding = get_embedding(content)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO mcp_documents (title, content, embedding) VALUES (%s, %s, %s);",
            (title, content, embedding)
        )
        conn.commit()
        print(f"Successfully added document: {title}")
    except Exception as e:
        print(f"Error adding document: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

def search_top_5(query_text):
    """Сұраққа ең ұқсас 5 құжатты базадан іздеп табу"""
    query_embedding = get_embedding(query_text)
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    cur.execute("""
        SELECT title, content, embedding <=> %s::vector AS distance 
        FROM mcp_documents 
        ORDER BY distance ASC 
        LIMIT 5;
    """, (query_embedding,))
    
    results = cur.fetchall()
    cur.close()
    conn.close()
    return results

def ask_rag(question):
    """RAG Пайплайн: Базадан мәлімет тауып, Groq арқылы жауап алу"""
    print("Bazada uqsas qujattar izdelip jatyr...")
    relevant_docs = search_top_5(question)
    
    # Табылған құжаттарды бір мәтінге біріктіру (Контекст құрау)
    context = ""
    for i, doc in enumerate(relevant_docs, 1):
        context += f"Doc {i} [{doc[0]}]: {doc[1]}\n\n"
        
    print("Groq-qa suranys jiberilude...")
    
    # Промпт дайындау және Groq-қа жіберу
    prompt = f"""Сен ақылды көмекшісің. Төменде берілген Контекстке сүйене отырып, қойылған Сұраққа нақты жауап бер.
Егер контексте жауап болмаса, өзіңнен ойдан шығарма.

КОНТЕКСТ:
{context}

СҰРАҚ:
{question}
"""

    chat_completion = GROQ_CLIENT.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.3-70b-versatile",
    )
    
    return chat_completion.choices[0].message.content


# ---- ТЕКСЕРУ ҮШІН ҚОЛДАНУ (ӨҢДЕЛГЕН ТАЗА НҰСҚАСЫ) ----
if __name__ == "__main__":
    import sys
    # Windows терминалы қазақша әріптерді дұрыс көрсетуі үшін UTF-8 қосамыз
    sys.stdout.reconfigure(encoding='utf-8')
    
    print("1. Bazany tazalap, jana malimunder engizilip jatyr...")
    
    # Базаны тазалау (TRUNCATE)
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("TRUNCATE TABLE mcp_documents;")
    conn.commit()
    cur.close()
    conn.close()
    
    # Нақты мәліметтерді қайта енгізу
    add_document("Zhasandi Intellekt", "Zhasandi intellekt (ZhI) — bul adamnyn intellektualdy funktsialaryn oryndai alatyn kompyuterlik basgarlamalar.")
    add_document("PostgreSQL derekter bazasi", "PostgreSQL — bul pgvector keneytuinin komegimen ZhIektorlaryn saqtai alatyn quatty derekter bazasy. Ol vector(768) tipindegi ulken tildik modelderdin embeddingterin saqtay alady.")
    add_document("Ollama quraly", "Ollama — bul kompyuterde jergilikti ulken tildik modelderdi iske qosuga arnalgan qural.")
    
    # Сұрақ қою және жауап алу
    сұрақ = "PostgreSQL кандай векторларды және қалай сақтай алады?"
    жауап = ask_rag(сұрақ)
    
    print("\n--- 🤖 GROQ-ТЫҢ НАҚТЫ ЖАУАБЫ ---")
    print(жауап)