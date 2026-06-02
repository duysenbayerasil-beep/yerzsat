import pytest
from hypothesis import given, strategies as st, settings
from benchmark_tools import analyze_user_intent_with_llm

# @settings(deadline=None) - боттың жауап беру жылдамдығына қарамастан, 
# тест құлап қалмауы үшін уақыт шектеуін алып тастаймыз.
# max_examples=50 - сынақтар санын белгілейміз (жеткілікті).
@settings(deadline=None, max_examples=50)
@given(st.text(min_size=1, max_size=100))
@pytest.mark.asyncio
async def test_fuzz_user_intent(text):
    """
    Hypothesis кез келген мәтін (fuzzing) жіберіп, боттың 
    құлап қалмауын (crash) тексереді.
    """
    # Тест жүріп жатқанын терминалда көру үшін print қолдануға болады, 
    # бірақ көп болса терминалды толтырып тастайды.
    result = await analyze_user_intent_with_llm(text)
    
    # 1. Боттың жауабы әрқашан сөздік (dict) болуы керек
    assert isinstance(result, dict), f"Күтілген нәтиже dict, бірақ мынау келді: {type(result)}"
    
    # 2. Нәтижеде міндетті түрде 'status' болуы керек
    assert "status" in result, f"Нәтижеден 'status' табылмады: {result}"
    
    # 3. Қосымша: Бос мәтін емес екенін тексеру (мысалы)
    assert result["status"] in ["text", "function_call", "error"], f"Белгісіз статус: {result['status']}"