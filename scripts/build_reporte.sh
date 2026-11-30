#!/usr/bin/env bash
# Build the final report for the professors (25 pages, letter) inside Docker. It does NOT touch the app or the database:
# it reuses the numbers already generated (docs/biblia/out/numeros.json) and the existing screenshots.
#
#   bash scripts/build_reporte.sh
#
# Source: docs/reporte/reporte.md (+ datos.yaml, build/). Output (git-ignored):
#   docs/reporte/out/reporte_enlaza.pdf            without names (blank lines on the cover)
#   docs/privado/reporte/reporte_enlaza.pdf        with the team names from docs/biblia/equipo.yaml (local only)
#   docs/reporte/out/paginas/pagina-NN.png         one image per page, to review them
#   docs/reporte/out/verificacion_*.md             checks: 25 pages, no "biblia", no missing numbers, nothing off the margins
# If the numbers are missing or old: bash scripts/build_biblia.sh --numeros (that one needs the database running).
set -euo pipefail
cd "$(dirname "$0")/.."

IMAGE=vela-biblia
RUN=(docker run --rm --init --ipc=host --network none --user "$(id -u):$(id -g)" -v "$PWD:/repo" -w /repo)
R=docs/reporte

[[ -f docs/biblia/out/numeros.json ]] || { echo "Falta docs/biblia/out/numeros.json: corre bash scripts/build_biblia.sh --numeros"; exit 1; }
echo "== Pull requests fusionados en main (contados desde git al momento del build)"
git fetch -q origin main 2>/dev/null || echo "  (sin red: se cuenta con la copia local de main)"
REF=$(git rev-parse -q --verify origin/main >/dev/null && echo origin/main || echo main)
PRS=$(git log "$REF" --format=%s | grep -cE '\(#[0-9]+\)$' || true)
mkdir -p "$R/out"
printf '{"prs_merged": %s, "source": "git log %s: commits squash con (#N) en el título, %s"}\n' "$PRS" "$REF" "$(date +%Y-%m-%d)" > "$R/out/git.json"
echo "  $PRS pull requests fusionados ($REF)"
echo "== Imagen (la misma de los demás documentos)"
docker build -q -t "$IMAGE" docs/biblia/build >/dev/null

if [[ -f docs/biblia/equipo.yaml ]]; then
  echo "== Versión con nombres (docs/privado/reporte/, fuera de Git)"
  NAMES=$("${RUN[@]}" "$IMAGE" python3 -c "import yaml; d = yaml.safe_load(open('docs/biblia/equipo.yaml')) or {}; print('|'.join(d.get('integrantes') or []))")
  "${RUN[@]}" -e NOMBRES="$NAMES" "$IMAGE" python3 "$R/build/build.py"
  "${RUN[@]}" -e PDF_OUT=docs/privado/reporte/reporte_enlaza.pdf "$IMAGE" node "$R/build/render.cjs"
  "${RUN[@]}" "$IMAGE" python3 "$R/build/verify.py" docs/privado/reporte/reporte_enlaza.pdf
fi

echo "== Versión sin nombres (la que puede circular)"
"${RUN[@]}" "$IMAGE" python3 "$R/build/build.py"
"${RUN[@]}" "$IMAGE" node "$R/build/render.cjs"
"${RUN[@]}" "$IMAGE" python3 "$R/build/verify.py" "$R/out/reporte_enlaza.pdf" --paginas "$R/out/paginas"

if [[ -f docs/biblia/equipo.yaml ]]; then
  echo "== Ningún archivo de Git trae los nombres del equipo"
  python3 - <<'EOF'
import subprocess, sys, yaml
names = (yaml.safe_load(open("docs/biblia/equipo.yaml")) or {}).get("integrantes") or []
files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "docs/reporte", "scripts/build_reporte.sh"], capture_output=True, text=True).stdout.split()
bad = [f for f in files for n in names if n and n.lower() in open(f, encoding="utf-8", errors="ignore").read().lower()]
print("  [FALLA] nombres en: " + ", ".join(sorted(set(bad))) if bad else "  [bien] sin nombres del equipo en los archivos de Git")
sys.exit(1 if bad else 0)
EOF
fi
echo "Listo: $R/out/reporte_enlaza.pdf"
