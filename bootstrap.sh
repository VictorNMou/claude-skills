#!/usr/bin/env bash
#
# bootstrap.sh — instala as skills e agentes deste repositório em
# ~/.claude/skills/ e ~/.claude/agents/ via symlink, para uso em qualquer
# máquina que tenha este repo clonado.
#
# Uso:
#   ./bootstrap.sh              # cria os symlinks que faltam
#   ./bootstrap.sh --dry-run    # só mostra o que seria feito
#
# Skills: qualquer diretório deste repo que contenha um SKILL.md é tratado
# como uma skill. O nome do symlink em ~/.claude/skills/ é o nome do
# diretório da skill (não o caminho completo) — então "pm-skills/
# pm-discovery" vira "~/.claude/skills/pm-discovery", igual a uma skill de
# nível raiz como "modular-optimizer-architecture". Isso deve ser mantido
# consistente ao adicionar skills novas: sem dois diretórios de skill com o
# mesmo nome base em lugares diferentes do repo.
#
# Agentes: todo arquivo .md dentro de agents/ (nível único, sem subpastas)
# vira um symlink de arquivo em ~/.claude/agents/<mesmo-nome>.md.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="${HOME}/.claude/skills"
AGENTS_SRC_DIR="${REPO_DIR}/agents"
AGENTS_DIR="${HOME}/.claude/agents"
DRY_RUN=false

if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=true
fi

mkdir -p "${SKILLS_DIR}"

created=0
skipped=0
conflicts=0

link_one() {
  # $1 = caminho de origem (dentro do repo)   $2 = caminho de destino (symlink)   $3 = rótulo para log
  local src="$1" target="$2" label="$3"

  if [[ -L "${target}" ]]; then
    local current_link
    current_link="$(readlink "${target}")"
    if [[ "${current_link}" == "${src}" ]]; then
      echo "= já ok:      ${label}"
      skipped=$((skipped + 1))
      return
    fi
    echo "! symlink existente aponta para outro lugar (${current_link}), pulando: ${label}"
    conflicts=$((conflicts + 1))
    return
  fi

  if [[ -e "${target}" ]]; then
    echo "! já existe algo (não symlink) em ${target}, pulando: ${label}"
    conflicts=$((conflicts + 1))
    return
  fi

  if [[ "${DRY_RUN}" == true ]]; then
    echo "+ criaria:    ${target} -> ${src}"
  else
    ln -s "${src}" "${target}"
    echo "+ criado:     ${label}"
  fi
  created=$((created + 1))
}

# --- Skills ---
while IFS= read -r -d '' skill_md; do
  skill_dir="$(dirname "${skill_md}")"
  skill_name="$(basename "${skill_dir}")"
  link_one "${skill_dir}" "${SKILLS_DIR}/${skill_name}" "skill: ${skill_name}"
done < <(find "${REPO_DIR}" -name "SKILL.md" -not -path "*/.git/*" -print0)

# --- Agentes ---
if [[ -d "${AGENTS_SRC_DIR}" ]]; then
  mkdir -p "${AGENTS_DIR}"
  while IFS= read -r -d '' agent_md; do
    agent_name="$(basename "${agent_md}")"
    link_one "${agent_md}" "${AGENTS_DIR}/${agent_name}" "agente: ${agent_name}"
  done < <(find "${AGENTS_SRC_DIR}" -maxdepth 1 -name "*.md" -print0)
fi

echo ""
echo "Resumo: ${created} criado(s), ${skipped} já ok, ${conflicts} conflito(s)."
if [[ "${conflicts}" -gt 0 ]]; then
  echo "Resolva os conflitos manualmente (remova ou renomeie o que está em ~/.claude/skills/ ou ~/.claude/agents/ antes de rodar de novo)."
fi
