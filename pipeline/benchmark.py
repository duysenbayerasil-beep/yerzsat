import time
import sys
# Жаңағы rag_pipeline.py файлындағы ask_rag функциясын шақырамыз
from rag_pipeline import ask_rag

def run_benchmark():
    # Терминалда қазақша әріптер дұрыс көрінуі үшін
    sys.stdout.reconfigure(encoding='utf-8')
    
    print("=== RAG ПАЙПЛАЙН БЕНЧМАРК ТЕСТІЛЕУІ БАСТАЛДЫ ===")
    
    # Тексеретін сұрағымыз
    test_question = "PostgreSQL қандай векторларды сақтай алады?"
    print(f"Сұрақ: {test_question}\n")
    
    # Уақытты өлшеуді бастаймыз
    start_time = time.time()
    
    # RAG пайплайнды іске қосамыз
    try:
        response = ask_rag(test_question)
        
        # Жұмыс аяқталғандағы уақыт
        end_time = time.time()
        
        # Жалпы кеткен уақытты есептеу (секундпен)
        execution_time = end_time - start_time
        
        print("\n=== ТЕСТІЛЕУ НӘТИЖЕСІ ===")
        print(f"🤖 ЖАУАП: {response}")
        print("---------------------------------")
        print(f"⏱️ Жалпы орындалу уақыты: {execution_time:.3f} секунд")
        print("=========================================")
        
    except Exception as e:
        print(f"Тест барысында қате шықты: {e}")

if __name__ == "__main__":
    run_benchmark()