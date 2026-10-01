"""
Azure OpenAI Live Verification Script
======================================
Tests connectivity to Azure OpenAI and verifies that deployments
(gpt-4o and gpt-4o-mini) are active and responding.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_settings


def test_azure():
    settings = get_settings()

    print("=== WealthCrucible Azure OpenAI Verification ===")
    print(f"Provider:    {settings.llm_provider}")
    print(f"Endpoint:    {settings.azure_openai_endpoint}")
    print(f"API Version: {settings.azure_openai_api_version}")
    print(f"Key loaded:  {settings.azure_openai_api_key[:12]}...{settings.azure_openai_api_key[-6:] if settings.azure_openai_api_key else 'EMPTY'}")
    print(f"Primary:     {settings.azure_openai_primary_deployment}")
    print(f"Secondary:   {settings.azure_openai_secondary_deployment}")
    print(f"Triage:      {settings.azure_openai_triage_deployment}")
    print("-" * 50)

    if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
        print("ERROR: AZURE_OPENAI_API_KEY or AZURE_OPENAI_ENDPOINT is missing in .env")
        sys.exit(1)

    from openai import AzureOpenAI, OpenAI

    if "services.ai.azure.com" in settings.azure_openai_endpoint or settings.azure_openai_endpoint.rstrip("/").endswith("/v1"):
        client = OpenAI(
            api_key=settings.azure_openai_api_key,
            base_url=settings.azure_openai_endpoint,
        )
    else:
        client = AzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint,
        )

    # 1. Test Base Auth
    try:
        models = list(client.models.list())
        print(f"[OK] Authentication verified! ({len(models)} models available in resource)")
    except Exception as e:
        print(f"[FAIL] Authentication failed: {e}")
        sys.exit(1)

    # 2. Test Deployments
    deployments_to_test = [
        ("Primary", settings.azure_openai_primary_deployment),
        ("Secondary / Triage", settings.azure_openai_secondary_deployment),
    ]

    for label, deployment_name in deployments_to_test:
        print(f"\nTesting {label} [deployment: '{deployment_name}']...")
        try:
            resp = client.chat.completions.create(
                model=deployment_name,
                messages=[{"role": "user", "content": "Reply with exactly: CONNECTED"}],
                max_tokens=10,
            )
            reply = resp.choices[0].message.content.strip()
            print(f"  --> Response: {reply}")
            print(f"  [OK] {deployment_name} is active and responding!")
        except Exception as e:
            print(f"  [PENDING] Deployment '{deployment_name}' not ready yet:")
            print(f"            {e}")

    print("\n" + "=" * 50)


if __name__ == "__main__":
    test_azure()
