import pytest
from harness.llm_provider import MockProvider, DeepSeekProvider, LLMProvider


def test_mock_provider_returns_fixed_reply():
    p = MockProvider()
    reply = p.chat([{"role": "user", "content": "hi"}])
    assert "reply" in reply.lower() or len(reply) > 0


def test_mock_provider_returns_deterministic():
    p = MockProvider()
    p.set_response("fixed_reply", 1)
    p.set_response("fixed_reply", 2)
    r1 = p.chat([{"role": "user", "content": "hello"}])
    r2 = p.chat([{"role": "user", "content": "hello"}])
    assert r1 == r2


def test_mock_provider_respects_rounds():
    p = MockProvider()
    p.set_response("round_2", 2)
    r1 = p.chat([])
    r2 = p.chat([])
    r3 = p.chat([])
    assert r2 == "round_2"
    assert r3 != "round_2"


def test_deepseek_provider_requires_api_key():
    with pytest.raises(ValueError, match="API key"):
        DeepSeekProvider(api_key="")
