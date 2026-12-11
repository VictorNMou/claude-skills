#!/usr/bin/env bash
# Simula o `pip install -r` de cada requirements no runtime alvo, sem cluster.
#
# Uso: simulate_resolution.sh <python> <constraints.txt> <requirements.txt>...
#   <python>          versão do Python do runtime alvo (ex.: 3.12)
#   <constraints.txt> libs base do runtime travadas (ex.: numpy==1.26.4, pyarrow==15.0.2),
#                     ver references/runtimes.md
#
# Resolve com `uv pip compile` para Linux x86_64 (mesmo critério do pip: versão mais nova
# que atende). Pacotes `natura-*` vêm do Nexus, fora da rede: são trocados pelas dependências
# declaradas no METADATA do cache local do uv (~/.cache/uv), quando existe. Linhas `-r`/`--`
# dos requirements são ignoradas: passe os arquivos incluídos como argumentos.
#
# Saída por arquivo: OK com as versões resolvidas das libs travadas, ou
# o conflito reportado pelo resolvedor (ex.: "neuralforecast==3.2.0 depends on tornado>=6.5.5").
set -uo pipefail

if [ $# -lt 3 ]; then
  sed -n '2,15p' "$0"; exit 2
fi
py=$1; cons=$2; shift 2
command -v uv >/dev/null || { echo "uv não encontrado"; exit 2; }
export UV_CACHE_DIR="${TMPDIR:-/tmp}/uvcache-sim"
work=$(mktemp -d "${TMPDIR:-/tmp}/simres.XXXXXX") || exit 2
locked=$(grep -vE '^\s*(#|$)' "$cons" | sed -E 's/[<>=!~].*//' | tr 'A-Z_' 'a-z-')

expand() {
  grep -vE '^\s*(#|-|$)' "$1" | while read -r line; do
    name=$(echo "$line" | sed -E 's/[<>=!~;[ ].*//' | tr 'A-Z-' 'a-z_')
    case "$name" in
      natura_*)
        ver=$(echo "$line" | sed -nE 's/.*==([^ ;]+).*/\1/p')
        meta=$(ls -d "$HOME"/.cache/uv/archive-v0/*/"${name}-${ver}.dist-info"/METADATA 2>/dev/null | head -1)
        if [ -n "$meta" ]; then
          grep '^Requires-Dist:' "$meta" | grep -v 'extra ==' | sed 's/^Requires-Dist: //'
        else
          echo "  AVISO: $line sem METADATA no cache do uv; dependências não simuladas" >&2
        fi ;;
      *) echo "$line" ;;
    esac
  done
}

rc_total=0; i=0
for req in "$@"; do
  i=$((i + 1)); n="req$i"
  echo "=== $req"
  expand "$req" > "$work/$n.in"
  if uv pip compile "$work/$n.in" -c "$cons" --python-version "$py" \
       --python-platform x86_64-manylinux_2_31 --no-header -o "$work/$n.txt" \
       >/dev/null 2>"$work/$n.err"; then
    echo "  OK"
    for p in $locked; do grep -iE "^${p}==" "$work/$n.txt" | sed 's/^/  /'; done
  else
    rc_total=1
    grep -v '^Resolved' "$work/$n.err" | sed 's/^/  /'
  fi
done
echo "(arquivos resolvidos em $work)"
exit $rc_total
