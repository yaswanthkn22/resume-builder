import pytest
from src.providers.factory import LLMProviderFactory
from src.providers.mock_provider import MockLLMProvider


@pytest.mark.asyncio
async def test_factory_resolves_mock_default():
    provider = LLMProviderFactory.get_provider("MOCK")
    assert provider.provider_name == "MOCK"
    
    # Test Strategist mock generation
    res = await provider.generate(
        messages=[{"role": "user", "content": "Analyze profile for Senior Backend Engineer"}],
        system_prompt="Career Strategist"
    )
    assert "Senior Distributed Systems Engineer" in res
    assert "Acme Cloud Inc" in res


@pytest.mark.asyncio
async def test_mock_architect_generation():
    provider = LLMProviderFactory.get_provider("MOCK")
    res = await provider.generate(
        messages=[{"role": "user", "content": "Generate Typst resume"}],
        system_prompt="Document Architect"
    )
    assert "#set page(" in res
    assert "Alex Morgan" in res


@pytest.mark.asyncio
async def test_mock_critic_generation():
    provider = LLMProviderFactory.get_provider("MOCK")
    res = await provider.generate(
        messages=[{"role": "user", "content": "Inspect resume"}],
        system_prompt="Quality Critic 5-pillar rubric"
    )
    assert "ats_keyword_pillar" in res
    assert "overall_score" in res


@pytest.mark.asyncio
async def test_real_provider_dummy_key_fails_cleanly():
    from src.providers.deepseek import DeepSeekProvider
    deepseek = DeepSeekProvider(api_key="dummy_deepseek_api_key")
    with pytest.raises(ValueError, match="not configured or dummy"):
        await deepseek.generate(messages=[{"role": "user", "content": "hello"}])


def test_env_configured_model_names():
    from src.config import settings
    from src.providers.deepseek import DeepSeekProvider
    from src.providers.anthropic_provider import AnthropicProvider
    from src.providers.openai_provider import OpenAIProvider
    from src.providers.gemini_provider import GeminiProvider

    dp = DeepSeekProvider(api_key="key", default_model=settings.DEEPSEEK_MODEL)
    ap = AnthropicProvider(api_key="key", default_model=settings.ANTHROPIC_MODEL)
    op = OpenAIProvider(api_key="key", default_model=settings.OPENAI_MODEL)
    gp = GeminiProvider(api_key="key", default_model=settings.GEMINI_MODEL)

    assert dp.default_model == settings.DEEPSEEK_MODEL
    assert ap.default_model == settings.ANTHROPIC_MODEL
    assert op.default_model == settings.OPENAI_MODEL
    assert gp.default_model == settings.GEMINI_MODEL
    assert len(settings.DEEPSEEK_MODEL) > 0
