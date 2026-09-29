"""Quick smoke test: fire a live call through OpenRouter."""
from src.config import get_settings
from src.llm_client import get_llm

settings = get_settings()
print(f"Key loaded: {settings.openrouter_api_key[:25]}...")

# Test triage model (cheapest)
llm = get_llm("triage", temperature=0.0)
response = llm.invoke("Reply with exactly one word: CONNECTED")
print(f"Triage (GPT-4o-mini): {response.content}")

# Test secondary model (DeepSeek)
llm2 = get_llm("secondary", temperature=0.0)
response2 = llm2.invoke("Reply with exactly one word: CONNECTED")
print(f"Secondary (DeepSeek): {response2.content}")

print("=== ALL MODELS VERIFIED ===")
