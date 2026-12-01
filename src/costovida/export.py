"""Exporta las tablas a CSV y a un Excel con formato."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SHEETS = {"resumen": "Resumen", "comparacion": "Comparación", "detalle": "Candidatos", "meta": "Metadatos"}


def write_csvs(tables: dict[str, pd.DataFrame], out_dir: Path, tag: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for key in ("comparacion", "resumen", "detalle"):
        p = out_dir / f"{key}_{tag}.csv"
        tables[key].to_csv(p, index=False, encoding="utf-8-sig")  # BOM: Excel abre bien las tildes/cirílico
        paths.append(p)
    return paths


def write_excel(tables: dict[str, pd.DataFrame], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    head_fill = PatternFill("solid", fgColor="1F3A5F")
    head_font = Font(color="FFFFFF", bold=True)
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        for key, sheet in SHEETS.items():
            df = tables[key]
            df.to_excel(xw, sheet_name=sheet, index=False)
            ws = xw.sheets[sheet]
            ws.freeze_panes = "B2"
            for cell in ws[1]:
                cell.fill, cell.font = head_fill, head_font
                cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.row_dimensions[1].height = 32
            for i, col in enumerate(df.columns, start=1):
                letter = get_column_letter(i)
                width = min(max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) + 2, 55) if len(df) else 14
                ws.column_dimensions[letter].width = width
                if "usd" in col.lower():
                    fmt = '"$"#,##0.00'
                elif col.endswith("_CRC"):
                    fmt = '"₡"#,##0'
                elif col.endswith("_RUB"):
                    fmt = '#,##0.00" ₽"'
                elif "pct" in col:
                    fmt = '+0.0"%";-0.0"%"'
                else:
                    fmt = None
                if fmt:
                    for row in ws.iter_rows(min_row=2, min_col=i, max_col=i):
                        row[0].number_format = fmt
            if key == "resumen":
                for cell in ws[ws.max_row]:
                    cell.font = Font(bold=True)
    return path
