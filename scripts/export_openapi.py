#!/usr/bin/env python3
"""
Export FastAPI OpenAPI 3.1 schema for all /api/v1/ routes.

Outputs to docs/openapi_v1.json
"""

import json
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Ensure src is importable
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from src.api.app import app


def main() -> int:
    # Get the OpenAPI schema
    openapi_schema = app.openapi()
    
    # Filter paths to only include /api/v1/ routes
    filtered_paths = {}
    for path, path_item in openapi_schema.get("paths", {}).items():
        if path.startswith("/api/v1/"):
            filtered_paths[path] = path_item
    
    # Create filtered schema
    filtered_schema = {
        "openapi": openapi_schema.get("openapi"),
        "info": openapi_schema.get("info"),
        "servers": openapi_schema.get("servers"),
        "paths": filtered_paths,
        "components": openapi_schema.get("components"),
        "security": openapi_schema.get("security"),
        "tags": openapi_schema.get("tags"),
    }
    
    # Ensure output directory exists
    output_path = Path(__file__).resolve().parent.parent / "docs" / "openapi_v1.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write JSON
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(filtered_schema, f, indent=2, ensure_ascii=False)
    
    print(f"Exported {len(filtered_paths)} /api/v1/ routes to {output_path}")
    
    # Validate JSON
    with open(output_path, "r", encoding="utf-8") as f:
        json.load(f)
    print("JSON validation: OK")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())