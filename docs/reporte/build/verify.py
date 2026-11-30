"""Final checks of the report PDF (runs inside the vela-biblia image, with poppler-utils).

  python3 docs/reporte/build/verify.py <pdf> [--paginas DIR]

- exactly PAGES pages (25)
- 0 mentions of "biblia" or "documento maestro" in the extracted text (case-insensitive)
- 0 missing numbers ("{{" left in the text) and every number used appears in the PDF
- the layout check of render.cjs found nothing outside the margins (out/paginas.json)
- with --paginas DIR: one PNG per page, to review each page as an image
Writes docs/reporte/out/verificacion.md and exits 1 on any failure.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

PAGES = 25
REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "docs" / "reporte" / "out"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("−", "-").replace("­", "")
    return re.sub(r"\s+", " ", s)


def main() -> None:
    pdf = Path(sys.argv[1])
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    flat = norm(text)
    flat_nolines = norm(text.replace("-\n", "").replace("\n", " "))
    checks: list[tuple[str, bool, str]] = []
    checks.append((f"exactamente {PAGES} páginas", pages == PAGES, f"{pages} páginas"))
    hits = re.findall(r"biblia|documento maestro", flat, re.I)
    checks.append(("0 menciones de «biblia» o «documento maestro»", not hits, f"{len(hits)} apariciones"))
    checks.append(("0 cifras faltantes", "{{" not in flat, "hay «{{» en el texto" if "{{" in flat else "ninguna"))
    not_found = []
    with open(OUT / "numeros_usados.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["fuente"].startswith("(gráfica)"):
                continue  # drawn as error bars in the chart, not printed as text
            t = norm(row["texto"])
            if t not in flat and t not in flat_nolines and t.replace(" ", "") not in flat_nolines.replace(" ", ""):
                not_found.append(f'{row["clave"]} = {row["texto"]}')
    checks.append(("cada cifra usada aparece en el PDF", not not_found, "; ".join(not_found[:8]) or "todas"))
    lay = json.loads((OUT / "paginas.json").read_text(encoding="utf-8"))
    checks.append(("ningún texto ni figura fuera de margen", not lay["overflow"], "; ".join(lay["overflow"][:5]) or "ninguno"))
    checks.append(("todas las imágenes cargaron", not lay["broken"], "; ".join(lay["broken"]) or "todas"))

    if "--paginas" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--paginas") + 1])
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("pagina-*.png"):
            old.unlink()
        subprocess.run(["pdftoppm", "-png", "-r", "70", str(pdf), str(d / "pagina")], check=True)

    lines = [f"# Verificación del reporte final\n", f"PDF: `{pdf}`\n", "| Revisión | Resultado | Detalle |", "|---|---|---|"]
    ok_all = True
    for name, ok, detail in checks:
        ok_all &= ok
        lines.append(f"| {name} | {'bien' if ok else 'FALLA'} | {detail} |")
    secs = ", ".join(f'{s["title"]} p. {s["page"]}' for s in lay["sections"] if s["title"])
    lines.append(f"\nSecciones: {secs}\n")
    (OUT / f"verificacion_{pdf.stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for name, ok, detail in checks:
        print(f"  [{'bien' if ok else 'FALLA'}] {name}: {detail}")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
