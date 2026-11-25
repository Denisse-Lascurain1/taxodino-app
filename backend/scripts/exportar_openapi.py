"""Exporta el esquema OpenAPI de la API a un archivo JSON.

Uso (desde backend/):  python -m scripts.exportar_openapi ../docs/api/v0.1.0/openapi.json
"""

import json
import sys
from pathlib import Path

from app.main import app


def main() -> None:
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "openapi.json")
    destino.parent.mkdir(parents=True, exist_ok=True)
    contenido = json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"
    destino.write_text(contenido, encoding="utf-8")
    print(f"OpenAPI exportado a {destino}")


if __name__ == "__main__":
    main()
