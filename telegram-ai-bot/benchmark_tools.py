import os
import json
import sys
import datetime
from groq import AsyncGroq  # 👈 Асинхронды Groq клиентін импорттаймыз
from dotenv import load_dotenv

load_dotenv()

# Windows терминалы қазақша әріптерден қате бермеуі үшін
if sys.platform.startswith('win'):
    sys.stdout.reconfigure(encoding='utf-8')

# 🔥 Гроқты АСИНХРОНДЫ клиентпен іске қосамыз
GROQ_CLIENT = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

# 1. Модельге ұсынылатын құралдар (Tools/Functions) тізімі
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_weather",
            "description": "Берілген қаланың ауа райын анықтау функциясы",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "Қала атауы, мысалы: Almaty, Astana, London"},
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "default": "celsius"}
                },
                "required": ["location"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "plan_google_calendar_event",
            "description": "Пайдаланушының мәтінінен күнтізбеге арналған оқиғаны, басталу және аяқталу уақытын анықтау функциясы",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string", 
                        "description": "Оқиғаның қысқаша атауы немесе мақсаты (мысалы: Асқармен кездесу, Футбол, Түскі ас)"
                    },
                    "start_time": {
                        "type": "string", 
                        "description": "Оқиғаның басталу уақыты ISO 8601 форматында (YYYY-MM-DDTHH:MM:SS), мысалы: 2026-06-02T14:00:00"
                    },
                    "end_time": {
                        "type": "string", 
                        "description": "Оқиғаның аяқталу уақыты ISO 8601 форматында (YYYY-MM-DDTHH:MM:SS). Егер айтылмаса, басталу уақытына 1 сағат қос."
                    },
                    "description": {
                        "type": "string", 
                        "description": "Оқиға туралы қосымша мәлімет немесе сипаттама (міндетті емес)"
                    }
                },
                "required": ["summary", "start_time", "end_time"]
            }
        }
    }
]

async def analyze_user_intent_with_llm(user_text: str):
    """
    Пайдаланушының мәтінін Groq (Llama 3) арқылы АСИНХРОНДЫ түрде талдап, 
    күнтізбеге немесе ауа райына арналған функцияны шақыру (Function Calling)
    """
    current_date_str = datetime.datetime.now().strftime("%Y-%m-%d (%A)")
    
    system_prompt = f"""
    Сен ақылды ассистентсің. Пайдаланушының сұранысын талдап, оған сәйкес келетін құралды (Tool) шақыр.
    Қазіргі нақты уақыт пен күн: {current_date_str}. Уақыт белдеуі: Азия/Алматы.
    
    Егер пайдаланушы кездесу, жоспар, оқиға туралы айтса (мысалы: "ертең сағат 14:00-де кездесу"), 
    міндетті түрде 'plan_google_calendar_event' функциясын тиісті даталарды есептеп шақыр.
    """
    
    try:
        # 🔥 Асинхронды түрде ИИ-ге сұраныс жібереміз (await қосылды)
        response = await GROQ_CLIENT.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text}
            ],
            tools=tools,
            tool_choice="auto"
        )
        
        message = response.choices[0].message
        
        # Егер ИИ функцияны шақыру керек деп шешсе
        if message.tool_calls:
            tool_call = message.tool_calls[0]
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            return {
                "status": "function_call",
                "function_name": function_name,
                "arguments": function_args
            }
        else:
            return {
                "status": "text",
                "content": message.content
            }
            
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Кодты асинхронды тексеруге арналған блок
if __name__ == "__main__":
    import asyncio
    
    async def main():
        print("=== КҮНТІЗБЕ ФУНКЦИЯСЫН ТЕКСЕРУ ===")
        test_prompt = "Ертең сағат 15:30-да Директормен жиналыс өткізуді жоспарлашы"
        
        print(f"Пайдаланушы сөзі: '{test_prompt}'")
        result = await analyze_user_intent_with_llm(test_prompt)
        print("\nИИ Талдау Қорытындысы:")
        print(json.dumps(result, indent=4, ensure_ascii=False))

    asyncio.run(main())