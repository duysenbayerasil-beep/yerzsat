import os
import json
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import Response
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from dotenv import load_dotenv

# Модульдерді импорттау
from web_server import handle_oauth_callback_fastapi
from calendar_integration import SCOPES, REDIRECT_URI, load_user_credentials, create_calendar_event
from benchmark_tools import analyze_user_intent_with_llm

load_dotenv()
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

TOKEN = "8806752385:AAG577awIpqhsgJ18QLiIGldA7HiPlBrXaw"
bot = Bot(token=TOKEN)
dp = Dispatcher()

# 🔥 СҰРАНЫСТАР ДҰРЫС ӨТУ ҮШІН СІЛТЕМЕЛЕР (Артында артық слэш / болмасын)
WEBHOOK_URL = "https://proud-control-substance.ngrok-free.dev"
WEBHOOK_PATH = f"/webhook/{TOKEN}"

# --- ТАПСЫРМА ЛОГИКАЛАРЫ (СЛУШАТЕЛИ) ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    creds = load_user_credentials(user_id)
    
    if creds:
        await message.answer("👋 Сәлем! Google Календарь аккаунтыңыз қосулы тұр. Маған кез келген оқиғаны жазыңыз, мен оны күнтізбеңізге қосамын!")
    else:
        with open('credentials.json', 'r') as f:
            config = json.load(f)['web']
        client_id = config['client_id']
        scope_str = "%20".join(SCOPES)
        
        auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth?"
            f"response_type=code&client_id={client_id}&"
            f"redirect_uri={REDIRECT_URI}&scope={scope_str}&"
            f"state={user_id}&access_type=offline&prompt=consent"
        )
        kb = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="🔗 Google Календарьды қосу", url=auth_url)]
        ])
        await message.answer("Бот арқылы Google Календарьға оқиғалар қосу үшін алдымен аккаунтыңызды байланыстырыңыз:", reply_markup=kb)

@dp.message()
async def handle_user_message(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text
    
    print(f"\n📩 Жаңа хабарлама келді: {user_text} (User ID: {user_id})")  # Тексеру үшін
    
    try:
        creds = load_user_credentials(user_id)
        if not creds:
            await message.answer("⚠️ Оқиғаны жоспарлау үшін алдымен /start командасын басып, Google аккаунтыңызды қосыңыз.")
            return

        await bot.send_chat_action(chat_id=message.chat.id, action="typing")
        
        # ИИ модулін шақыру
        analysis = await analyze_user_intent_with_llm(user_text)
        print(f"🤖 ИИ талдау нәтижесі: {analysis}")  # Терминалдан көру үшін
        
        # Егер ИИ-ден қате келсе
        if analysis.get("status") == "error":
            print(f"❌ ИИ Ишкі қатесі: {analysis.get('message')}")
            await message.answer("🤖 Кешіріңіз, ИИ модулінде қате шықты.")
            return

        if analysis.get("status") == "function_call" and analysis.get("function_name") == "plan_google_calendar_event":
            args = analysis.get("arguments", {})
            result = create_calendar_event(
                user_id=user_id,
                summary=args.get("summary"),
                start_time=args.get("start_time"),
                end_time=args.get("end_time"),
                description=args.get("description", "Telegram бот арқылы қосылды")
            )
            
            if result["status"] == "success":
                response_text = (
                    f"📅 **Жаңа оқиға күнтізбеңізге қосылды!**\n\n"
                    f"📌 **Атауы:** {args.get('summary')}\n"
                    f"⏰ **Басталуы:** {str(args.get('start_time')).replace('T', ' ')}\n"
                    f"⏳ **Аяқталуы:** {str(args.get('end_time')).replace('T', ' ')}\n\n"
                    f"🔗 [Google Календарьдан көру]({result['link']})"
                )
                await message.answer(response_text, parse_mode="Markdown")
            else:
                await message.answer(f"❌ Календарьға қосу кезінде қате кетті: {result['message']}")
        elif analysis.get("status") == "text":
            await message.answer(analysis.get("content"))
            
    except Exception as general_error:
        # 🔥 Кез келген ішкі қатені терминалға шығарып тастаймыз:
        print(f"\n💥 БОТ ІШІНДЕ ТӨТЕНШЕ ҚАТЕ ШЫҚТЫ:\n{general_error}\n")
        await message.answer("⚠️ Хабарламаны өңдеу кезінде ішкі қате кетті.")

# --- WEBHOOK ПЕН AUTOMATIC NGROK / LIFESPAN ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 🚀 Сұраныстар дұрыс өту үшін сілтеменің толық форматын дұрыстаймыз
    webhook_full_url = f"{WEBHOOK_URL}{WEBHOOK_PATH}"
    
    # Тіркеу алдында ескі кептеліп қалған сұраныстарды тазалап (drop_pending_updates), жаңасын бекітеміз
    await bot.set_webhook(url=webhook_full_url, drop_pending_updates=True)
    print(f"\n🚀 FastAPI Webhook сәтті орнатылды: {webhook_full_url}\n")
    
    yield
    
    # Graceful Shutdown
    print("🛑 Серver тоқтатылуда... Webhook дренажы басталды...")
    await bot.delete_webhook() 
    await dp.storage.close()   
    await bot.session.close()  
    print("💤 Барлық процестер қауіпсіз тоқтатылды.")

# FastAPI қолданбасын құру
app = FastAPI(lifespan=lifespan)

# 🔥 Маңызды: Telegram Webhook роуты (FastAPI бұл жолды анық көруі керек)
# 🔥 Тек осы роутты жаңартып жіберіңіз:
@app.post(WEBHOOK_PATH)
async def bot_webhook(request: Request):
    try:
        update_json = await request.json()
        
        # Келген мәліметті терминалдан көру үшін (бақылау)
        print(f"📩 Telegram-нан келген JSON: {update_json}")
        
        update = types.Update(**update_json)
        await dp.feed_update(bot=bot, update=update)
        return Response(status_code=status.HTTP_200_OK)
    except Exception as e:
        # 🔥 Міне осы жер қатені анық көрсетіп береді:
        import traceback
        print("\n💥 WEBHOOK ІШІНДЕ НАҚТЫ ҚАТЕ ШЫҚТЫ:")
        traceback.print_exc()  # Бүкіл қатенің тарихын басады
        return Response(status_code=status.HTTP_200_OK)
        
# OAuth2 веб-сервер роуты
@app.get("/oauth2callback")
async def oauth_callback(request: Request):
    return await handle_oauth_callback_fastapi(request)

if __name__ == '__main__':
    import uvicorn
    # Ботты жергілікті 8080 портында іске қосамыз
    uvicorn.run(app, host="127.0.0.1", port=8080)