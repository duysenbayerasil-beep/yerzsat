import os
import asyncio
from aiogram import Router, F, types
from aiogram.filters import Command
import ollama  # Локальді Llama 3-пен жұмыс істеу үшін
from services.groq_service import GroqService
from services.db_service import (
    get_chat_history, 
    save_chat_history, 
    save_user_to_db,
    toggle_user_privacy,
    is_user_private
)

# MCP Агрегаторын импорттаймыз
from services.mcp_services import MCPAggregator

# Роутерді жариялаймыз
router = Router()

# =====================================================================
# 1-БЛОК ЖӘНЕ 3-БЛОК (13-ТАПСЫРМА): СТАРТ ЖӘНЕ ГИБРИДТІ РЕЖИМ
# =====================================================================

@router.message(Command("start"))
async def cmd_start(message: types.Message, db_pool):
    """/start командасы келгенде орындалады"""
    await save_user_to_db(
        db_pool, 
        message.from_user.id, 
        message.from_user.username or "NoUsername", 
        message.from_user.full_name
    )
    await message.answer(
        f"Сәлем, {message.from_user.full_name}! Маған мәтін немесе дауыстық хабарлама жібере аласыз! 🎙️\n\n"
        "⚡ Әдепкі бойынша жүйе жылдам жұмыс істейтін бұлтты **Groq AI** режимінде.\n"
        "🔒 Тек қана өз компьютеріңізде жұмыс істейтін приватты режимге өту үшін `/private` командасын басыңыз."
    )


@router.message(Command("private"))
async def cmd_private(message: types.Message, db_pool):
    """13-тапсырма: Приватты (локальді) режимді қосу/өшіру"""
    await save_user_to_db(
        db_pool, 
        message.from_user.id, 
        message.from_user.username or "NoUsername", 
        message.from_user.full_name
    )
    
    is_private = await toggle_user_privacy(db_pool, message.from_user.id)
    
    if is_private:
        await message.answer(
            "🔒 **Приватты режим іске қосылды!**\n\n"
            "🤖 Енді сіздің сұраныстарыңыз бұлтқа (Groq) жіберілмейді. "
            "Олар тек осы компьютердегі локальді **Ollama (Llama 3)** арқылы өңделеді.\n"
            "⚠️ Ескерту: Локальді модельдің өңдеу жылдамдығы компьютеріңіздің қуаттылығына байланысты."
        )
    else:
        await message.answer(
            "⚡ **Стандартты режимге ауыстыңыз!**\n\n"
            "🚀 Сұраныстар жоғары жылдамдық пен сапа үшін қайтадан бұлтты **Groq API** жүйесі арқылы өңделеді."
        )


@router.message(F.voice)
async def handle_voice_message(message: types.Message, db_pool):
    """Дауыстық хабарлама келгенде гибридті режимге (Groq/Ollama) сай өңдейді"""
    print("!!! БОТ ТЕЛЕГРАМНАН ДАУЫСТЫҚ ХАБАРЛАМАНЫ ҚАБЫЛДАДЫ !!!")
    
    await save_user_to_db(
        db_pool, 
        message.from_user.id, 
        message.from_user.username or "NoUsername", 
        message.from_user.full_name
    )
    
    # Пайдаланушының қазіргі приваттылық күйін тексереміз
    private_mode = await is_user_private(db_pool, message.from_user.id)
    
    reply_msg = await message.answer("🎙️ Дауысыңызды тыңдап жатырмын...")

    try:
        voice = message.voice
        file_info = await message.bot.get_file(voice.file_id)
        temp_file_name = f"voice_{message.from_user.id}_{voice.file_id}.ogg"
        
        await message.bot.download_file(file_info.file_path, temp_file_name)
        await reply_msg.edit_text("🔤 Сөздерді мәтінге айналдырып жатырмын (Whisper)...")

        # Дауысты тану (Groq Whisper қызметі)
        recognized_text = await GroqService.speech_to_text(temp_file_name)

        if not recognized_text or recognized_text.startswith("Қате"):
            await reply_msg.edit_text("Кешіріңіз, дауысыңызды тани алмадым. Қайталап көріңізші.")
            return

        # Базадан чат тарихын (контекстті) жүктейміз
        history = await get_chat_history(db_pool, message.chat.id)
        history.append({"role": "user", "content": recognized_text})

        # --- 13-ТАПСЫРМА: ГИБРИДТІ ТАҢДАУ БӨЛІМІ ЖӘНЕ ВИЗУАЛДЫ ИНДИКАТОР ---
        if private_mode:
            # 🔒 ЛОКАЛЬДІ OLLAMA РЕЖИМІ
            await reply_msg.edit_text(f"🗣️ **Сіз айттыңыз:** {recognized_text}\n\n🔒 *Локальді Llama 3 жауап дайындап жатыр (Приватты режим)...*")
            
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: ollama.chat(model='llama3', messages=history)
            )
            ai_response = response['message']['content']
            
            # Визуалды индикатор қосамыз
            ai_response += "\n\n---\n🔒 *[LOCAL MODE - OLLAMA]*"
        else:
            # ⚡ БҰЛТТЫ GROQ РЕЖИМІ
            await reply_msg.edit_text(f"🗣️ **Сіз айттыңыз:** {recognized_text}\n\n⚡ *Бұлтты Groq жауап дайындап жатыр (Жылдам режим)...*")
            
            # GroqService-тегі chat_completion арқылы тарихты жіберіп, жауап аламыз
            ai_response = await GroqService.chat_completion(history)
            
            # Визуалды индикатор қосамыз
            ai_response += "\n\n---\n⚡ *[CLOUD MODE - GROQ API]*"
        # -----------------------------------------------------------------

        history.append({"role": "assistant", "content": ai_response})
        await save_chat_history(db_pool, message.chat.id, history)

        await reply_msg.edit_text(ai_response)

        if os.path.exists(temp_file_name):
            os.remove(temp_file_name)

    except Exception as e:
        print(f"Дауысты өңдеуде қате кетті: {e}")
        await reply_msg.edit_text("Хабарламаны өңдеу кезінде ішкі қате орын алды.")


# =====================================================================
# 2-БЛОК: МСР КОМАНДАЛАРЫ (ЛОКАЛЬДІ AGGREGATOR ОҚШАУЛАУЫ ЕНГІЗІЛДІ)
# =====================================================================

@router.message(Command("files"))
async def cmd_files(message: types.Message):
    """7-тапсырма: MCP Filesystem арқылы каталогты оқу"""
    await message.answer("📁 MCP Filesystem арқылы файлдар оқылып жатыр...")
    try:
        mcp_manager = MCPAggregator()
        result = await mcp_manager.route_tool_call("fs__list_directory", arguments={})
        await message.answer(f"📁 **Каталог ішіндегі файлдар:**\n\n{result}")
    except Exception as e:
        await message.answer(f"Файлдарды алу кезінде қате шықты: {e}")


@router.message(Command("mcp_users"))
async def cmd_mcp_users(message: types.Message):
    """8-тапсырма: Студент рөлімен базаны қарау"""
    try:
        mcp_manager = MCPAggregator()
        result = await mcp_manager.route_tool_call("pg__query_users", arguments={"_client_role": "student"})
        await message.answer(f"📊 **База мәліметтері (Рөл: Student):**\n{result}")
    except Exception as e:
        await message.answer(f"Қате: {e}")


@router.message(Command("mcp_stats_teacher"))
async def cmd_mcp_stats_teacher(message: types.Message):
    """9-тапсырма: Мұғалім рөлімен статистиканы көру"""
    try:
        mcp_manager = MCPAggregator()
        result = await mcp_manager.route_tool_call("pg__get_user_stats", arguments={"_client_role": "teacher"})
        await message.answer(f"📈 **Жүйе статистикасы (Рөл: Teacher):**\n{result}")
    except Exception as e:
        await message.answer(f"Қате: {e}")


@router.message(Command("mcp_csv_broken"))
async def cmd_mcp_csv_broken(message: types.Message):
    """9-тапсырма: Студент рөлімен Админ құралын бұзып шақыру"""
    try:
        mcp_manager = MCPAggregator()
        result = await mcp_manager.route_tool_call("pg__export_to_csv_admin", arguments={"_client_role": "student"})
        await message.answer(f"⚠️ **Нәтиже:**\n{result}")
    except Exception as e:
        await message.answer(f"Қате: {e}")


# =====================================================================
# 3-БЛОК: МСР АГРЕГАТОР, РЕСУРСТАР МЕН ПРОМПТТАР (10, 11-ТАПСЫРМАЛАР)
# =====================================================================

@router.message(Command("mcp_tools_list"))
async def cmd_mcp_tools_list(message: types.Message):
    """10-тапсырма: Барлық сервердің құралдарын біріктіріп көрсету"""
    await message.answer("🔄 Агрегатор 3 серверге бір уақытта қосылып, құралдарды жинап жатыр...")
    try:
        mcp_manager = MCPAggregator()
        tools = await mcp_manager.discover_all_tools()
        reply = "🛠️ **Агрегатордағы біріктірілген құралдар тізімі:**\n\n"
        for t in tools:
            reply += f"🔹 **Құрал аты:** `{t['name']}`\n📝 **Сипаттамасы:** {t['description']}\n\n"
        await message.answer(reply)
    except Exception as e:
        await message.answer(f"Құралдар тізімін жинауда қате шықты: {e}")


@router.message(Command("mcp_call_weather"))
async def cmd_mcp_call_weather(message: types.Message):
    """10-тапсырма: Маршрутизацияны тексеру (api__get_weather құралын шақыру)"""
    await message.answer("📡 Агрегатор сұранысты префикс бойынша `custom-api` серверіне бағыттап жатыр...")
    try:
        mcp_manager = MCPAggregator()
        res = await mcp_manager.route_tool_call("api__get_weather", arguments={"city": "Алматы"})
        await message.answer(f"🌤️ **Ауа райы серверінен келген жауап:**\n\n{res}")
    except Exception as e:
        await message.answer(f"Маршрутизация барысында қате кетті: {e}")


@router.message(Command("mcp_resources"))
async def cmd_mcp_resources(message: types.Message):
    """11-тапсырма: Ресурстарды тізіп шығару және оқу"""
    try:
        list_manager = MCPAggregator()
        res_list = await list_manager.get_mcp_resources()
        reply = "📋 **Қолжетімді MCP Ресурстары (Базадан есеп шаблондары):**\n\n" + "\n".join(res_list)
        await message.answer(reply)
        
        await message.answer("📥 Тізімдегі `db://templates/welcome_report` ресурсы оқылуда...")
        
        read_manager = MCPAggregator()
        content = await read_manager.read_mcp_resource("db://templates/welcome_report")
        await message.answer(f"📄 **Ресурс мәтіні (Мазмұны):**\n`{content}`")
        
    except Exception as e:
        await message.answer(f"Ресурс хаттамасымен жұмыс істеуде қате кетті: {e}")


@router.message(Command("mcp_prompts"))
async def cmd_mcp_prompts(message: types.Message):
    """11-тапсырма: Дайын промпттарды көрсету"""
    try:
        mcp_manager = MCPAggregator()
        prompts = await mcp_manager.get_mcp_prompts()
        reply = "💡 **Алдын ала реттелген MCP Промпттары (Prompts):**\n\n" + "\n".join(prompts)
        await message.answer(reply)
    except Exception as e:
        await message.answer(f"Промпттарды жүктеу кезінде қате шықты: {e}")