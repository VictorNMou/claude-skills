# claude-skills

Skills e agentes pessoais do Claude Code (`~/.claude/skills/` e `~/.claude/agents/`),
versionados em git para poderem ser levados de uma máquina para outra.

## Uso em uma máquina nova

```bash
git clone https://github.com/VictorNMou/claude-skills.git ~/GitHub/claude-skills
~/GitHub/claude-skills/bootstrap.sh
```

Pode clonar em qualquer pasta — o script descobre o próprio caminho em tempo de
execução, não depende de `~/GitHub/claude-skills` especificamente.

O `bootstrap.sh` faz duas coisas:

- **Skills**: encontra todo diretório do repo que tenha um `SKILL.md` e cria um symlink
  de diretório em `~/.claude/skills/<nome-da-skill>`.
- **Agentes**: encontra todo `.md` dentro de `agents/` e cria um symlink de arquivo em
  `~/.claude/agents/<nome-do-agente>.md`.

Rodar de novo depois de adicionar algo novo é seguro — só cria o que ainda não existe
(`--dry-run` mostra o que faria sem alterar nada).

## Atualizar uma skill ou agente

Como o arquivo/pasta em `~/.claude/skills/` ou `~/.claude/agents/` é só um symlink,
editar direto pelo caminho do repo (ou pelo symlink, dá no mesmo) e depois
`git add`/`commit`/`push` normalmente já propaga para qualquer outra máquina no próximo
`git pull`.

## Conteúdo deste repo

Skills (`SKILL.md` em cada pasta):

- `modular-optimizer-architecture` — playbook para decompor otimizadores MILP/Pyomo
  monolíticos em módulos YAML-driven testáveis.
- `modular-optimizer-new-problem` — checklist para começar um problema novo do zero dentro
  de um framework já modularizado (sem código legado envolvido).
- `modular-optimizer-convert-problem` — checklist para converter um otimizador já existente
  (script/notebook) em um problema dentro do framework.
- `optimization-as-is-to-be-assessment` — playbook para produzir um documento de avaliação
  técnica AS-IS/TO-BE de um otimizador em produção, para consumo de stakeholder.
- `optimization-model-conceptual-writeup` — playbook para documentar a formulação
  matemática de um modelo de otimização (negócio + equação lado a lado) e aprofundar uma
  característica estrutural/limitação com caminhos de mitigação comparados.
- `optframework-consultant` — consultor conversacional específico do opt-base-framework:
  explica arquitetura, o contrato Rules/YAML e extension points, sem escrever código a
  menos que pedido explicitamente.
- `pm-skills/pm-discovery`, `pm-skills/pm-planning`, `pm-skills/pm-write-obsidian`,
  `pm-skills/pm-create-agents` — quarteto de descoberta/planejamento/execução de projeto
  com persistência em vault Obsidian.

Agentes (`agents/*.md`, formato Claude Code):

- `ai-engineer`, `data-scientist`, `operations-research`, `project-manager`,
  `software-engineer`, `solutions-architect`, `ux-ui-designer`.
