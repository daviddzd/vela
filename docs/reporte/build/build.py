"""Build the final report (docs/reporte/out/reporte.html) from docs/reporte/reporte.md.

Runs inside the vela-biblia image (python3-markdown, python3-yaml). It never touches the database or the app:
every figure comes from docs/biblia/out/numeros.json (generated earlier by the numbers script) or from
docs/reporte/datos.yaml (the few values that are not in numeros.json, each with its source).

Syntax of reporte.md:
  # Title {#id}            a section: starts a new page and goes to the index
  ## Subtitle {#id}        a subsection (subjects): goes to the index
  {{ key }}                a number from numeros.json / datos.yaml; an unknown key stops the build
  ![Caption](path){.ancho|.media|.chica|.celular}   numbered figure with its source line
  {{ grafica sirag }}      bar chart of the simulation, drawn from the keys
  ```mermaid ... ```       diagram (drawn by render.cjs)
  {{ referencias cita1; cita2; ... }}   APA list taken from docs/biblia/referencias.yaml + datos.yaml

Environment: NOMBRES="Nombre 1|Nombre 2" puts the team names on the cover (private version only).
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

import markdown
import yaml

REPO = Path(__file__).resolve().parents[3]
REP = REPO / "docs" / "reporte"
OUT = REP / "out"
NUMBERS = REPO / "docs" / "biblia" / "out" / "numeros.json"
REFS = REPO / "docs" / "biblia" / "referencias.yaml"
SOURCE_LINE = "captura de la plataforma · datos sintéticos"

MONTHS = "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
# Digits allowed in the prose without a key: years, dates, article numbers, PM2.5/O3, 911, p90, qwen3, ids.
ALLOWED_DIGITS = re.compile(
    r"(?m)(?:\b(?:19|20)\d\d\b(?:-\d\d)?|\bF1\b|\b\d{1,2} de (?:" + MONTHS + r")\b|\bart(?:s)?\. \d+(?:, \d+)*(?: y \d+)?"
    r"|PM2\.5|PM10|O₃|\b911\b|\bp90\b|\bp < 0\.05\b|\bAPA 7\b|\b6\.º\b|Figura \d+|\b16:9\b|qwen3|IN[S]-[A-E]|\bA1\d\b|\b100 notas\b|\b100 frases\b|\b60 años\b|PostgreSQL 16|^\s*\d+\. |markdown=.1.|sector 62)"
)

used: dict[str, str] = {}
missing: list[str] = []


def load_numbers() -> dict[str, dict]:
    if not NUMBERS.exists():
        sys.exit(f"ERROR: falta {NUMBERS.relative_to(REPO)}. Genera las cifras con: bash scripts/build_biblia.sh --numeros")
    nums = json.loads(NUMBERS.read_text(encoding="utf-8"))
    extra = yaml.safe_load((REP / "datos.yaml").read_text(encoding="utf-8")) or {}
    for k, v in (extra.get("numeros") or {}).items():
        nums[k] = {"text": str(v["texto"]), "source": v["fuente"]}
    # Merged pull requests: counted from git by scripts/build_reporte.sh at build time (out/git.json)
    gitinfo = OUT / "git.json"
    if not gitinfo.exists():
        sys.exit("ERROR: falta docs/reporte/out/git.json (lo escribe scripts/build_reporte.sh)")
    g = json.loads(gitinfo.read_text(encoding="utf-8"))
    nums["rep.prs_fusionados"] = {"text": str(g["prs_merged"]), "source": g["source"]}
    # Field diagnosis: state computed from the repository (interview summaries in docs/diagnostico/entrevistas/)
    folder = REPO / "docs" / "diagnostico" / "entrevistas"
    n = len([p for p in folder.glob("E*.md")]) if folder.exists() else 0
    nums["rep.entrevistas"] = {"text": str(n), "source": "docs/diagnostico/entrevistas/ (archivos E*.md)"}
    nums["rep.diagnostico_estado"] = {
        "text": ("en curso: la guía, el consentimiento verbal y la plantilla están listos, pero todavía no hay entrevistas "
                 "registradas, así que no se presentan hallazgos") if n == 0 else
                (f"con {n} entrevistas registradas"),
        "source": "docs/diagnostico/",
    }
    return nums


NUMS = load_numbers()


def num(key: str) -> str:
    if key not in NUMS:
        missing.append(key)
        return f'<span class="missing">{{{{ {key} }}}}</span>'
    used[key] = NUMS[key].get("source", "")
    cls = "num" if len(NUMS[key]["text"]) <= 30 else "numtext"
    return f'<span class="{cls}">{html.escape(NUMS[key]["text"])}</span>'


def val(key: str) -> float:
    """Numeric value of a key (for charts)."""
    if key not in NUMS:
        missing.append(key)
        return 0.0
    used[key] = NUMS[key].get("source", "")
    return float(re.sub(r"[^0-9.\-]", "", str(NUMS[key].get("value", NUMS[key]["text"])).replace("−", "-")))


def chart_sirag() -> str:
    """Horizontal bars: p90 wait of high priority, normal scenario, with the 95 % interval (from the keys)."""
    rows = [("Despacho humano", "human_dispatcher", "#3A5B76"), ("Más cercano", "nearest", "#3A5B76"),
            ("Prioridad por riesgo", "risk_priority", "#137273"), ("Riesgo + tráfico", "risk_plus_live_traffic", "#137273"),
            ("Enlaza con límite de tiempo", "vela_timeout", "#137273")]
    x0, w, bh, gap, top = 200, 400, 26, 12, 10
    vmax = 30.0
    parts = []
    for i, (label, pol, color) in enumerate(rows):
        k = f"sim.normal.{pol}.high_wait_p90_min"
        v = val(k)
        lo, hi = (float(x) for x in NUMS[k + ".ci"]["text"].split("–"))
        used[k + ".ci"] = "(gráfica) " + NUMS[k + ".ci"]["source"]
        y = top + i * (bh + gap)
        sx = lambda t: x0 + w * t / vmax
        parts.append(f'<text x="{x0 - 8}" y="{y + bh * .68}" text-anchor="end" class="lbl">{label}</text>')
        parts.append(f'<rect x="{x0}" y="{y}" width="{sx(v) - x0:.1f}" height="{bh}" fill="{color}" rx="3"/>')
        parts.append(f'<text x="{x0 + 6}" y="{y + bh * .7}" class="val">{html.escape(NUMS[k]["text"])}</text>')
        cy = y + bh / 2
        parts.append(f'<line x1="{sx(lo):.1f}" x2="{sx(hi):.1f}" y1="{cy}" y2="{cy}" stroke="#1B2B38" stroke-width="2"/>')
        for e in (lo, hi):
            parts.append(f'<line x1="{sx(e):.1f}" x2="{sx(e):.1f}" y1="{cy - 6}" y2="{cy + 6}" stroke="#1B2B38" stroke-width="2"/>')
    h = top + len(rows) * (bh + gap)
    svg = (f'<svg viewBox="0 0 640 {h}" class="chart" role="img" aria-label="Espera p90 de prioridad alta por política">'
           f'<style>.lbl{{font:13px "Atkinson Hyperlegible";fill:#1B2B38}}.val{{font:700 13px "Plus Jakarta Sans";fill:#fff}}</style>'
           + "".join(parts) + "</svg>")
    return svg


def references(spec: str) -> str:
    wanted = [c.strip() for c in spec.split(";") if c.strip()]
    pool = yaml.safe_load(REFS.read_text(encoding="utf-8"))
    extra = (yaml.safe_load((REP / "datos.yaml").read_text(encoding="utf-8")) or {}).get("referencias") or []
    pool = pool + extra
    out = []
    for c in wanted:
        hits = [r for r in pool if c in r["cita"]]
        if not hits:
            missing.append(f"referencia «{c}»")
            continue
        for r in hits:
            if r["apa"] not in out:
                out.append(r["apa"])
    out.sort(key=lambda s: re.sub(r"[^a-z]", "", s.lower().replace("á", "a").replace("é", "e").replace("í", "i")
                                  .replace("ó", "o").replace("ú", "u")))
    items = "".join(f"<p>{markdown.markdown(a)[3:-4]}</p>" for a in out)
    return f'<div class="refs">{items}</div>'


fig_no = 0


def figure(m: re.Match) -> str:
    global fig_no
    fig_no += 1
    alt, path, cls = m.group(1), m.group(2), (m.group(3) or "").strip(" {}.")
    src = REPO / path
    if not src.exists():
        missing.append(f"imagen {path}")
    rel = os.path.relpath(src, OUT)
    return (f'<figure class="{cls or "ancho"}" data-fig="{fig_no}"><img src="{html.escape(rel)}" alt="{html.escape(alt)}"/>'
            f'<figcaption><b>Figura {fig_no}.</b> {alt} <span class="src">Fuente: {SOURCE_LINE}.</span></figcaption></figure>')


FIG_OR_DIAGRAM = r"!\[([^\]]*)\]\(([^)]+)\)(\{[^}]*\})?|```mermaid\n(.*?)```\s*\nPie: ([^\n]*)"


def figure_or_diagram(m: re.Match) -> str:
    """Images and Mermaid diagrams share one counter, in document order."""
    global fig_no
    if m.group(4) is None:
        return "\n\n" + figure(m) + "\n\n"
    fig_no += 1
    return (f'\n\n<figure class="ancho diagram" data-fig="{fig_no}"><pre class="mermaid">{html.escape(m.group(4))}</pre>'
            f'<figcaption><b>Figura {fig_no}.</b> {m.group(5)} <span class="src">Fuente: elaboración del equipo a partir de '
            f'los componentes del sistema.</span></figcaption></figure>\n\n')


def chart_figure(caption: str, svg: str, source: str) -> str:
    global fig_no
    fig_no += 1
    return (f'<figure class="ancho chartfig" data-fig="{fig_no}">{svg}<figcaption><b>Figura {fig_no}.</b> {caption} '
            f'<span class="src">Fuente: {source}.</span></figcaption></figure>')


def lint_digits(md: str) -> list[str]:
    """Hand-typed numbers are not allowed: every digit in the prose must come from a key (or be a year, a date...)."""
    text = re.sub(r"\{\{.*?\}\}", "", md, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\{#[^}]*\}", "", text)
    text = re.sub(r"`[^`]*`", "", text)
    bad = []
    for i, line in enumerate(text.splitlines(), 1):
        clean = ALLOWED_DIGITS.sub("", line)
        if re.search(r"\d", clean):
            bad.append(f"  línea ~{i}: {line.strip()[:120]}")
    return bad


def build() -> None:
    md = (REP / "reporte.md").read_text(encoding="utf-8")
    bad = lint_digits(md)
    if bad:
        sys.exit("ERROR: cifras escritas a mano en reporte.md (usa {{ clave }}):\n" + "\n".join(bad))
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)

    sections = re.split(r"(?m)^# ", md)
    body, toc = [], []
    for s in sections[1:]:
        head, _, rest = s.partition("\n")
        mh = re.match(r"(.*?)\s*\{#([\w-]+)\}\s*$", head)
        title, sid = (mh.group(1), mh.group(2)) if mh else (head, f"s{len(toc)}")
        toc.append((1, sid, title))
        for sub in re.finditer(r"(?m)^## (.*?)\s*\{#([\w-]+)\}\s*$", rest):
            toc.append((2, sub.group(2), sub.group(1)))
        text = rest
        text = re.sub(r"\{\{\s*grafica sirag\s*\}\}",
                      lambda m: chart_figure(
                          "Espera p90 de las solicitudes de prioridad alta en el escenario normal, por política de asignación "
                          "(barra: promedio de las réplicas; línea: intervalo de confianza del " + NUMS["cfg.confidence"]["text"] + ").",
                          chart_sirag(), "SIRAG-D, resultados de la simulación · datos sintéticos"), text)
        text = re.sub(r"\{\{\s*referencias (.*?)\}\}", lambda m: references(m.group(1)), text, flags=re.S)
        text = re.sub(r"\{\{\s*([\w.\-:]+)\s*\}\}", lambda m: num(m.group(1)), text)
        text = re.sub(FIG_OR_DIAGRAM, figure_or_diagram, text, flags=re.S)
        inner = markdown.markdown(text, extensions=["tables", "attr_list", "md_in_html", "sane_lists"], output_format="html5")
        inner = re.sub(r"<h2([^>]*)>(.*?)\s*\{#([\w-]+)\}</h2>", r'<h2 id="\3"\1>\2</h2>', inner)
        if sid == "materias":  # each subject starts a page and names the running header
            inner = inner.replace("<h2 ", '<h2 class="runtitle" ')
        cls = "section"
        body.append(f'<section class="{cls}" id="{sid}"><h1 class="sec-title runtitle">{html.escape(title)}</h1>{inner}</section>')

    toc_html = "".join(
        f'<li class="toc-l{lvl}"><a href="#{sid}"><span>{html.escape(t)}</span></a></li>' for lvl, sid, t in toc)
    names = [n for n in os.environ.get("NOMBRES", "").split("|") if n.strip()]
    team = ("".join(f"<li>{html.escape(n)}</li>" for n in names) if names
            else "".join('<li class="blank">&nbsp;</li>' for _ in range(4)))
    cover = f"""
<section class="cover">
  <img class="cover-logo" src="../../../frontend/public/logo-white.svg" alt="Enlaza · cuidado coordinado"/>
  <p class="cover-kicker">Reporte final del proyecto integrador</p>
  <h1 class="cover-title">Enlaza · <span>cuidado coordinado</span></h1>
  <p class="cover-sub">Plataforma para coordinar el cuidado de personas mayores en la Ciudad de México: operación,
  simulación, voz, visualización, negocio y ética en un solo sistema.</p>
  <div class="cover-meta">
    <p><b>Universidad Nacional «Rosario Castellanos» (UNRC)</b></p>
    <p>Licenciatura en Ciencia de Datos para Negocios · 6.º semestre · periodo 2026-2</p>
    <p>Coloquio de la Evidencia Integradora · 1 de diciembre de 2026</p>
    <p class="cover-team-h">Equipo</p>
    <ul class="cover-team">{team}</ul>
  </div>
  <p class="cover-foot">Prototipo académico · datos sintéticos. Ninguna persona, paciente ni institución de este reporte es real.</p>
</section>"""
    toc_block = f'<section class="toc"><h1 class="toc-title runtitle">Índice</h1><ol>{toc_html}</ol></section>'
    page = f"""<!doctype html><html lang="es-MX"><head><meta charset="utf-8"><title>Enlaza · Reporte final</title>
<link rel="stylesheet" href="assets/fonts.css"><link rel="stylesheet" href="../build/style.css"></head>
<body>{cover}{toc_block}{''.join(body)}</body></html>"""
    if missing:
        sys.exit("ERROR: faltan claves, referencias o imágenes:\n  " + "\n  ".join(sorted(set(missing))))
    if re.search(r"biblia|documento maestro", re.sub(r'src="[^"]*"', "", page), re.I):
        sys.exit("ERROR: el reporte menciona la biblia o el documento maestro")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reporte.html").write_text(page, encoding="utf-8")
    with open(OUT / "numeros_usados.csv", "w", encoding="utf-8") as f:
        f.write("clave,texto,fuente\n")
        for k in sorted(used):
            f.write(f'"{k}","{NUMS[k]["text"]}","{used[k]}"\n')
    print(f"HTML listo: {len(used)} cifras, {fig_no} figuras, {len(toc)} entradas del índice")


if __name__ == "__main__":
    build()
