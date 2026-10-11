import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from fastapi.testclient import TestClient
from src.api.app import app
c = TestClient(app)

tests = [
    ('GET', '/', None, 'Homepage'),
    ('GET', '/health', None, 'Health'),
    ('GET', '/api/v1/health', None, 'API Health'),
    ('GET', '/api/v1/backtest/SHIELD', None, 'Backtest SHIELD'),
    ('GET', '/api/v1/backtest/CORE', None, 'Backtest CORE'),
    ('GET', '/api/v1/backtest/EDGE', None, 'Backtest EDGE'),
    ('POST', '/api/v1/ria-copilot', {'query': 'What is SIP?', 'mode': 'glossary'}, 'RIA Copilot Glossary'),
    ('POST', '/api/v1/ria-copilot', {'query': 'What is LTCG tax rate?', 'mode': 'glossary'}, 'RIA Copilot LTCG'),
    ('POST', '/api/v1/ria-copilot', {'query': 'Can RIA sell insurance?', 'mode': 'boundary_check'}, 'RIA Boundary Check'),
    ('POST', '/api/v1/ria-copilot', {'query': 'Show all SEBI disclosures', 'mode': 'disclosures'}, 'RIA Disclosures'),
    ('POST', '/api/v1/ria-copilot', {'query': 'Can an RIA sell insurance?', 'mode': 'query'}, 'RIA Query Insurance'),
    ('GET', '/api/v1/model-portfolio/SHIELD', None, 'Model Portfolio SHIELD'),
    ('GET', '/api/v1/model-portfolio/CORE', None, 'Model Portfolio CORE'),
    ('GET', '/api/v1/model-portfolio/EDGE', None, 'Model Portfolio EDGE'),
    ('POST', '/api/v1/pipeline/advisor/chat', {'latest': 'Rs 25 lakh', 'use_llm': False}, 'Advisor Chat Capital'),
    ('POST', '/api/v1/pipeline/advisor/chat', {'latest': '3 to 5 years', 'profile': {'deployment_capital': 2500000}, 'use_llm': False}, 'Advisor Chat Horizon'),
    ('GET', '/sample-portfolio', None, 'Sample Portfolio'),
    ('GET', '/api/v1/governance/TCS', None, 'Governance TCS'),
    ('POST', '/api/v1/pipeline/rebalance', {'universe': [], 'macro_snapshot': {'india_vix': 15.0, 'rbi_repo_rate': 6.5, 'rbi_repo_rate_change_3m': 0.0, 'fii_net_flow_30d_cr': 5000.0, 'dii_net_flow_30d_cr': 3000.0, 'usd_inr': 83.5, 'gsec_10y_yield': 7.0}, 'dry_run': True}, 'Rebalance Pipeline'),
]

for method, path, params, label in tests:
    try:
        if method == 'GET':
            r = c.get(path, params=params)
        else:
            r = c.post(path, json=params or {})
        ok = r.status_code in (200, 201)
        status = 'OK' if ok else 'FAIL'
        msg = r.text[:100]
        print(f"{status} | {r.status_code:3d} | {label:35s} | {msg}")
    except Exception as e:
        print(f"ERR  |      | {label:35s} | {str(e)[:100]}")
