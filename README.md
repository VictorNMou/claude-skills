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

## Segurança

- `seguranca/bloqueio-databricks.md` — bloqueio técnico do Claude Code a qualquer workspace
  Databricks (regras `deny`, sandbox com rede em lista de permissão, plugin desativado):
  camadas, instalação, como conferir, liberar domínio e reverter.
- `seguranca/managed-settings.json` — fonte versionada do bloqueio, instalada com `sudo` em
  `/Library/Application Support/ClaudeCode/managed-settings.json`. Não é tocado pelo
  `bootstrap.sh`.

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
- `optimizer-to-supervisor-agent` — playbook pra expor um problema já modularizado no
  opt-base-framework como tool de um Databricks Supervisor Agent (registro MLflow pyfunc no
  UC, UC Function via `ai_query`, armadilhas de assinatura/latência/erro), extraído do
  trabalho real no `promo_alloc` (repo `ml_poc_opt_genie`).
- `pm-skills/pm-discovery`, `pm-skills/pm-planning`, `pm-skills/pm-write-obsidian`,
  `pm-skills/pm-create-agents` — quarteto de descoberta/planejamento/execução de projeto
  com persistência em vault Obsidian.
- `mlflow-best-practices` — melhores práticas de instrumentação MLflow para treino de
  modelos clássicos (LightGBM/XGBoost/sklearn): log do artefato com signature, curva de
  convergência por round, comparação de candidatos, seleção de campeão e promoção no
  Model Registry (UC) com aliases.
- `demand-forecasting-lightgbm` — metodologia para forecast de demanda segmentado
  (categoria/produto/região) com LightGBM: diagnosticar viés persistente vs. ruído, decidir
  modelo standalone vs. pooled/combinado, alvo relativo contra limitação de extrapolação de
  árvore, ajuste empírico do `p` do Tweedie (ou grade, em série única), correção de viés por
  origem simulada no backtest, e consolidação de múltiplos modelos finais num artefato só
  quando o registro formal está bloqueado.
- `natura-forecast-categorias` — roteiro para levar uma categoria de planejamento da Natura
  do modelo v2 ao fechamento no `forecast_categorias_plan`: diagnóstico, rodadas em ordem
  (ocasiões, desconto, alvo por consultora ativa, Tweedie, correção de viés), leitura do
  `compara_rodadas` contra baselines justos e registro; traz o caso de PERFUMARIA. Segue o
  formato do `natura-agent-skills` (frontmatter do marketplace e `README.md`), para virar PR
  lá.
- `natura-forecast-relatorio-categoria` — gera e publica a página única (Artifact) das
  categorias fechadas, com visão geral e uma aba por categoria: métrica final contra os baselines, previsão × real no backtest, features e
  resposta ao desconto; traz a célula de exportação do `compara_rodadas`, o template HTML e o
  script que injeta o JSON. Mesmo formato do marketplace.
- `natura-databricks-runtime-bump` — roteiro para subir o `spark_version` dos job clusters de
  um repositório com Asset Bundle: versão mínima pela feature Delta, escolha do LTS, auditoria
  de pins e wheels (`scripts/check_wheels.sh`), simulação do `pip install` com as libs base
  do runtime travadas (`scripts/simulate_resolution.sh`), riscos de código (ANSI do Spark 4),
  consistência treino/scoring, falhas comuns e validação; traz o caso Avon d-110
  (14.3 → 18 → 16.4 LTS).

Agentes (`agents/*.md`, formato Claude Code):

- `ai-engineer`, `data-scientist`, `operations-research`, `project-manager`,
  `software-engineer`, `solutions-architect`, `ux-ui-designer`.
- `optimizer-productionizer` — carrega a skill `optimizer-to-supervisor-agent` e conduz a
  produtização de ponta a ponta (código + deploy Databricks), a partir de um problema já
  modularizado e rodando localmente.
- `agente-de-revisao-codigo`, `agente-de-revisao-ml`, `agente-de-testes` — trio de revisão/
  qualidade (código, modelagem/ML, cobertura de teste).
