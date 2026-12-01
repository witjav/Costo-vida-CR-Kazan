"""Configuración del proyecto."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "output"
HISTORY_DIR = ROOT / "data" / "history"   # serie temporal (CSV pequeños, se versionan en git)
DOCS_DIR = ROOT / "docs"                  # panel web (GitHub Pages sirve esta carpeta)

# Punto de referencia para elegir la tienda Magnit (centro de Kazán)
KAZAN_COORDS = (55.7963, 49.1088)

# Respaldo si no hay internet para el tipo de cambio (1 USD = X moneda local).
# Actualiza estos valores manualmente si los usas.
FX_FALLBACK = {"CRC": 454.24, "RUB": 83.21}
