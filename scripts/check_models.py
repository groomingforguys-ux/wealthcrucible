"""Check which models are available on OpenRouter."""
import httpx
from src.config import get_settings

settings = get_settings()

resp = httpx.get(
    "https://openrouter.ai/api/v1/models",
    headers={"Authorization": f"Bearer {settings.openrouter_api_key}"},
    timeout=15,
)

models = resp.json().get("data", [])

# Find Anthropic / Claude models
claude_models = [m for m in models if "claude" in m.get("id", "").lower() or "anthropic" in m.get("id", "").lower()]
deepseek_models = [m for m in models if "deepseek" in m.get("id", "").lower()]

print("=== CLAUDE MODELS ===")
for m in sorted(claude_models, key=lambda x: x["id"])[:15]:
    pricing = m.get("pricing", {})
    print(f"  {m['id']:<50s} prompt=${pricing.get('prompt','?')}/tok  completion=${pricing.get('completion','?')}/tok")

print("\n=== DEEPSEEK MODELS ===")
for m in sorted(deepseek_models, key=lambda x: x["id"])[:10]:
    pricing = m.get("pricing", {})
    print(f"  {m['id']:<50s} prompt=${pricing.get('prompt','?')}/tok  completion=${pricing.get('completion','?')}/tok")
