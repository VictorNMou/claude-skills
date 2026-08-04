# claude-skills

Skills pessoais do Claude Code (`~/.claude/skills/`), versionadas em git para poderem
ser levadas de uma máquina para outra.

## Uso em uma máquina nova

```bash
git clone https://github.com/VictorNMou/claude-skills.git ~/GitHub/claude-skills
~/GitHub/claude-skills/bootstrap.sh
```

O `bootstrap.sh` encontra todo diretório deste repo que tenha um `SKILL.md` e cria um
symlink correspondente em `~/.claude/skills/<nome-da-skill>` apontando para dentro do
clone. Rodar de novo depois de adicionar uma skill nova é seguro — ele só cria o que
ainda não existe (`--dry-run` mostra o que faria sem alterar nada).

## Atualizar uma skill

Como `~/.claude/skills/<nome>` é só um symlink, editar a skill em qualquer lugar (direto
pelo caminho do repo, ou pelo symlink) e depois `git add`/`commit`/`push` normalmente já
propaga para qualquer outra máquina no próximo `git pull`.

## Skills neste repo

- `modular-optimizer-architecture` — playbook para decompor otimizadores MILP/Pyomo
  monolíticos em módulos YAML-driven testáveis.
- `pm-skills/pm-discovery`, `pm-skills/pm-planning`, `pm-skills/pm-write-obsidian`,
  `pm-skills/pm-create-agents` — quarteto de descoberta/planejamento/execução de projeto
  com persistência em vault Obsidian.
