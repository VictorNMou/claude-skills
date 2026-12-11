#!/usr/bin/env bash
#
# check_wheels.sh — informa, para cada pacote pinado (pkg==versão) de um requirements.txt,
# se o PyPI tem wheel compatível com Linux x86_64 para a versão de Python indicada.
# Só consulta a API JSON do PyPI; não instala nem baixa pacotes.
#
# Uso: check_wheels.sh <python-version, ex. 3.12> <requirements.txt>
#
# Saída por pacote:
#   OK      <pkg>==<ver>  <wheel encontrada>
#   SEM     <pkg>==<ver>  (nenhuma wheel cpXY/abi3/py3-none para Linux x86_64)
#   ERRO    <pkg>==<ver>  (versão não encontrada no PyPI, ou pacote de índice privado)

set -uo pipefail

if [[ $# -ne 2 ]]; then
  echo "Uso: $0 <python-version> <requirements.txt>" >&2
  exit 2
fi

PYVER="${1//./}"
REQ="$2"

grep -E '^[A-Za-z0-9_.-]+==[^ ;#]+' "$REQ" | sed -E 's/[ ;#].*$//' | while IFS= read -r line; do
  pkg="${line%%==*}"
  ver="${line#*==}"
  json=$(curl -s -m 20 "https://pypi.org/pypi/${pkg}/${ver}/json")
  if [[ -z "$json" ]] || ! grep -q '"filename"' <<<"$json"; then
    echo "ERRO    ${pkg}==${ver}"
    continue
  fi
  wheel=$(grep -oE '"filename": *"[^"]+\.whl"' <<<"$json" \
    | sed -E 's/.*"([^"]+)"/\1/' \
    | grep -E '(manylinux[^-]*x86_64|-any)\.whl$' \
    | grep -E "cp${PYVER}-|abi3|py3-none|py2\.py3-none" \
    | head -1)
  if [[ -n "$wheel" ]]; then
    echo "OK      ${pkg}==${ver}  ${wheel}"
  else
    echo "SEM     ${pkg}==${ver}"
  fi
done
