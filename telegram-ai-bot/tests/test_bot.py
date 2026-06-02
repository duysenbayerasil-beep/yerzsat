import pytest
import datetime
from unittest.mock import AsyncMock, patch
from aiogram.types import Message, Chat, User

# Өз файлдарымыздан ИИ функциясын шақырамыз
from benchmark_tools import analyze_user_intent_with_llm

@pytest.mark.asyncio
@patch('benchmark_tools.GROQ_CLIENT')  # Groq клиентін Mock-қа аламыз
async def test_analyze_user_intent_calendar(mock_groq_client):
    """
    Тест 1: Пайдаланушы кездесу туралы жазғанда ИИ талдауын тексеру
    """
    mock_response = AsyncMock()
    mock_message = AsyncMock()
    
    mock_tool_call = AsyncMock()
    mock_tool_call.function.name = "plan_google_calendar_event"
    mock_tool_call.function.arguments = '{"summary": "Директормен жиналыс", "start_time": "2026-06-02T15:30:00", "end_time": "2026-06-02T16:30:00"}'
    
    mock_message.tool_calls = [mock_tool_call]
    mock_message.content = None
    mock_response.choices = [AsyncMock(message=mock_message)]
    
    mock_groq_client.chat.completions.create = AsyncMock(return_value=mock_response)

    user_text = "Ертең сағат 15:30-да Директормен жиналыс өткізуді жоспарлашы"
    result = await analyze_user_intent_with_llm(user_text)

    assert result["status"] == "function_call"
    assert result["function_name"] == "plan_google_calendar_event"
    assert result["arguments"]["summary"] == "Директормен жиналыс"
    print("\n✅ ИИ функциясын тексеру тесті сәтті өтті!")


@pytest.mark.asyncio
@patch('bot.load_user_credentials')  # Базадан оқуды Mock-қа аламыз
async def test_cmd_start_new_user(mock_load_creds):
    """
    Тест 2: Жаңа пайдаланушы /start басқанда боттың сәлемдесуін тексеру (Pydantic-қауіпсіз)
    """
    from bot import cmd_start

    # Пайдаланушының токені базада жоқ деп бекітеміз
    mock_load_creds.return_value = None

    # Жасанды aiogram нысандарын құру
    chat = Chat(id=1398741690, type="private")
    user = User(id=1398741690, is_bot=False, first_name="yerzsat")
    
    message = Message(
        message_id=412,
        date=datetime.datetime.now(datetime.timezone.utc),
        chat=chat,
        from_user=user,
        text="/start"
    )

    # 🔥 Pydantic-ті айналып өтіп, .answer() әдісін Mock-қа аламыз:
    with patch.object(Message, 'answer', new_callable=AsyncMock) as mock_answer:
        # Хендлерді іске қосамыз
        await cmd_start(message)

        # Тексерулер
        mock_answer.assert_called_once()
        called_text = mock_answer.call_args[0][0]
        
        assert "Google" in called_text or "⚠️" in called_text or "Сәлем" in called_text
        print("\n✅ /start командасын тексеру тесті сәтті өтті!")