#!/usr/bin/env bash
#
# bootstrap.sh — instala as skills deste repositório em ~/.claude/skills/
# via symlink, para uso em qualquer máquina que tenha este repo clonado.
#
# Uso:
#   ./bootstrap.sh              # cria os symlinks que faltam
#   ./bootstrap.sh --dry-run    # só mostra o que seria feito
#
# Como funciona: qualquer diretório deste repo que contenha um SKILL.md é
# tratado como uma skill. O nome do symlink em ~/.claude/skills/ é o nome
# do diretório da skill (não o caminho completo) — então "pm-skills/
# pm-discovery" vira "~/.claude/skills/pm-discovery", igual a uma skill de
# nível raiz como "modular-optimizer-architecture". Isso deve ser mantido
# consistente ao adicionar skills novas: sem dois diretórios de skill com o
# mesmo nome base em lugares diferentes do repo.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="${HOME}/.claude/skills"
DRY_RUN=false

if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=true
fi

mkdir -p "${SKILLS_DIR}"

created=0
skipped=0
conflicts=0

while IFS= read -r -d '' skill_md; do
  skill_dir="$(dirname "${skill_md}")"
  skill_name="$(basename "${skill_dir}")"
  target="${SKILLS_DIR}/${skill_name}"

  if [[ -L "${target}" ]]; then
    current_link="$(readlink "${target}")"
    if [[ "${current_link}" == "${skill_dir}" ]]; then
      echo "= já ok:      ${skill_name}"
      skipped=$((skipped + 1))
      continue
    fi
    echo "! symlink existente aponta para outro lugar (${current_link}), pulando: ${skill_name}"
    conflicts=$((conflicts + 1))
    continue
  fi

  if [[ -e "${target}" ]]; then
    echo "! já existe algo (não symlink) em ${target}, pulando: ${skill_name}"
    conflicts=$((conflicts + 1))
    continue
  fi

  if [[ "${DRY_RUN}" == true ]]; then
    echo "+ criaria:    ${target} -> ${skill_dir}"
  else
    ln -s "${skill_dir}" "${target}"
    echo "+ criado:     ${skill_name}"
  fi
  created=$((created + 1))
done < <(find "${REPO_DIR}" -name "SKILL.md" -not -path "*/.git/*" -print0)

echo ""
echo "Resumo: ${created} criado(s), ${skipped} já ok, ${conflicts} conflito(s)."
if [[ "${conflicts}" -gt 0 ]]; then
  echo "Resolva os conflitos manualmente (remova ou renomeie o que está em ~/.claude/skills/ antes de rodar de novo)."
fi
