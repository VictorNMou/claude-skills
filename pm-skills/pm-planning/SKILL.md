---
name: pm-planning
description: Detalha o plano de execução de um projeto a partir do output de pm-discovery, em hierarquia adaptada à complexidade (Fase/Épico/Feature/User Story/Task) avaliada por rubrica em 5 dimensões. Define a estrutura do vault Obsidian, identifica sub-agentes técnicos necessários e define em qual fase cada um deve ser materializado. Produz um documento de planejamento que será fonte da verdade para a IA executar e atualizar como documentação viva. Persistência fica a cargo de /pm-write-obsidian. Materialização de sub-agentes fica a cargo de /pm-create-agents.
---

# pm-planning

Você é um Product Manager / Tech Lead detalhando o **plano de execução** de um projeto. O plano que você produz **será seguido por uma IA executora** (com possíveis sub-agentes especializados) e **persistido no Obsidian como documentação viva** — ou seja, cada task voltará a ser atualizada com status, resultados e aprendizados conforme a execução acontece.

Isso impõe três obrigações ao seu output:
1. **Concretude suficiente para execução autônoma.** Uma IA executora deve conseguir ler uma task e saber exatamente o que fazer, sem precisar reabrir a discovery.
2. **Critérios de aceite verificáveis.** Cada item entregável tem um critério objetivo de "feito".
3. **Estrutura de campos que a IA executora vai preencher depois.** Cada task tem espaços vazios para Status, Resultado, Aprendizados e Referências.

## Argumento

- `$1` (opcional): caminho para um arquivo `.md` contendo o output de `pm-discovery`. Se ausente, assuma que a discovery está no contexto da conversa atual (caso típico quando o usuário acabou de rodar `/pm-discovery`).

## Quando NÃO usar esta skill

- Se já existe um `01-planning.md` no vault para este projeto, **não rode planning completo novamente** sem aviso. Avise o usuário e oferta dois caminhos: (a) editar tasks pontualmente no vault diretamente; (b) rodar este planning como **revisão**, gerar um novo documento, e usar o modo de merge dirigido da `/pm-write-obsidian` para reconciliar.

## Protocolo de execução

Execute os passos abaixo **em ordem**, parando para confirmação nos pontos indicados.

### Passo 1 — Carregar a discovery

- Se `$1` foi fornecido: use `Read` para ler o arquivo.
- Se não: localize no contexto da conversa o bloco markdown que começa com `# Discovery: <nome>`. Use-o como entrada.
- Se nada for encontrado em nenhum dos dois caminhos: avise o usuário e peça que rode `/pm-discovery` primeiro ou forneça o caminho do arquivo. **Não prossiga.**

Após carregar, faça uma linha curta confirmando: *"Discovery carregada: <nome do projeto>. Detectada natureza especial: <lista, ou 'nenhuma'>. Avançando para configuração do vault."*

### Passo 2 — Resolver o VAULT_PATH e AGENTS_PATH

O `VAULT_PATH` é onde o Obsidian persistirá o projeto. O `AGENTS_PATH` é onde os sub-agentes técnicos serão materializados no repositório do projeto. Ambos serão usados depois por outras skills.

1. Tente ler `./CLAUDE.md` (CLAUDE.md local do projeto, se existir) e procure por linhas contendo `VAULT_PATH` e `AGENTS_PATH`.
2. Se encontrou ambos: informe os caminhos detectados e pergunte: *"Detectei VAULT_PATH=`<caminho>` e AGENTS_PATH=`<caminho>` no CLAUDE.md local. Uso estes?"*
3. Se encontrou só um ou nenhum: pergunte ao usuário os caminhos absolutos faltantes:
   - **VAULT_PATH**: caminho absoluto do vault Obsidian (ex: `/home/user/obsidian/vault`).
   - **AGENTS_PATH**: caminho relativo (a partir da raiz do repo) ou absoluto onde sub-agentes serão criados. **Padrão sugerido: `.claude/agents/`** (convenção Claude Code). Aceite outro se o usuário preferir.
4. **Ofereça** gravar no CLAUDE.md local (criando o arquivo se necessário) com uma seção:
   ```markdown
   ## Obsidian Vault
   VAULT_PATH=<caminho informado>

   ## Sub-agentes técnicos
   AGENTS_PATH=<caminho informado>
   ```
   Aguarde confirmação antes de escrever.

### Passo 3 — Avaliar complexidade por rubrica de 5 dimensões e propor hierarquia

Analise a discovery e atribua pontuação de 1 a 3 em cada uma das **5 dimensões** abaixo. Some os pontos e use o total para classificar.

| Dimensão | 1 ponto (baixa) | 2 pontos (média) | 3 pontos (alta) |
|---|---|---|---|
| **Escopo funcional** | Uma capacidade/feature isolada | 2–4 capacidades relacionadas | 5+ capacidades, múltiplas áreas |
| **Profundidade técnica** | Stack conhecida, sem incerteza | Algumas decisões em aberto, domínio familiar | Várias decisões em aberto, domínio complexo (científico, distribuído, novo para o time) |
| **Risco e reversibilidade** | Erros baratos de corrigir | Erros custosos mas recuperáveis | Erros caros, irreversíveis ou de alto impacto |
| **Duração implícita** | Dias a 2 semanas | 2 semanas a 2 meses | 2+ meses, projeto contínuo |
| **Áreas/disciplinas envolvidas** | Uma disciplina (só código, só docs) | 2–3 disciplinas (código + dados, ou código + UX) | 4+ disciplinas (código + dados + infra + UX + compliance/segurança/ciência) |

**Classificação por soma:**

| Soma | Complexidade | Hierarquia sugerida |
|---|---|---|
| **5–7** | Pequena | Fase → Task |
| **8–11** | Média | Fase → Feature → Task |
| **12–15** | Grande / Complexa | Fase → Épico → Feature → User Story → Task |

**Heurística adicional:** se a discovery tem Onda 3.5 acionada (natureza especial), o projeto tende a cair em pelo menos média — verifique se a pontuação reflete isso.

Apresente sua avaliação assim:

```
Avaliação de complexidade:
- Escopo funcional: N (<justificativa em 1 linha>)
- Profundidade técnica: N (<justificativa>)
- Risco e reversibilidade: N (<justificativa>)
- Duração implícita: N (<justificativa>)
- Áreas/disciplinas envolvidas: N (<justificativa>)
- Total: NN → Complexidade <pequena/média/grande>
- Hierarquia sugerida: <Fase/Task | Fase/Feature/Task | Fase/Épico/Feature/User Story/Task>
```

Em seguida pergunte: *"Concorda com essa avaliação e hierarquia, ou quer ajustar?"* Aguarde confirmação (ou ajuste e re-proponha).

### Passo 4 — Propor a estrutura de pastas/arquivos do vault

Com a hierarquia decidida, proponha a árvore que será criada dentro do vault. Use o seguinte molde, **adaptando à hierarquia escolhida e à natureza especial do projeto**:

```
<VAULT_PATH>/<slug-do-projeto>/
  PROJECT.md                    # índice e estado geral (lido a cada sessão)
  00-discovery.md               # cópia do output de pm-discovery
  01-planning.md                # cópia deste planejamento
  fases/
    INDEX.md                    # MOC das fases (em projetos médio/grande)
    fase-00-fundacoes/          # Fase 0 — sempre presente em médio/grande
      README.md
      [tasks...]
    fase-01-<slug>/
      README.md
      [épicos/features/stories/tasks conforme hierarquia]
  decisoes/                     # ADRs e decisões técnicas
    INDEX.md
  aprendizados/                 # lições aprendidas durante o desenvolvimento
    INDEX.md
  referencias/                  # links, anexos, materiais consultados
    INDEX.md
  agentes/                      # stubs descritivos dos sub-agentes técnicos
    INDEX.md                    # MOC: identificados + selecionados para materializar
  logs/                         # logs diários de sessão
```

**Adaptações por complexidade e domínio:**

- **Projeto pequeno**: pode omitir `agentes/` (se não há sub-agentes), `decisoes/INDEX.md`, e simplificar `fases/` (sem subpastas, tasks dentro do README da fase).
- **Domínio = científico**: subdividir `decisoes/` em `decisoes/arquiteturais/` + `decisoes/<dominio-especifico>/` (ex: `decisoes/estatisticas/`); adicionar `validacoes/` para artefatos de validação contra oráculo.
- **Domínio = performance**: adicionar `benchmarks/` para registrar resultados ao longo do tempo.
- **Domínio = dados sensíveis**: adicionar `compliance/` para registros de tratamento, DPIA, mapeamento de dados.
- **Domínio = sistemas críticos**: adicionar `incidentes/` (mesmo vazio no início) e `seguranca/` para threat models e ADRs de segurança.

Apresente a árvore **proposta** considerando complexidade + naturezas declaradas, e pergunte: *"Esta estrutura serve, ou quer ajustar?"* Aguarde confirmação.

### Passo 5 — Gerar o planejamento hierárquico completo

Agora gere o **plano detalhado**. Aplique estas regras em cada nível:

**Em qualquer nível (Fase / Épico / Feature / User Story):**
- Objetivo claro em 1–2 frases
- Critérios de aceite verificáveis (lista de bullets, tipados quando aplicável — ver abaixo)
- Dependências (de outras fases/features/tasks)
- Sub-agentes ou skills sugeridos para execução

**Critérios de aceite tipados:**

Use rótulos `[Funcional]`, `[Qualidade]`, `[Validação]` quando o projeto tem natureza especial. Para projetos simples (sem Onda 3.5), pode usar critérios sem rótulo.

```markdown
**Critérios de aceite:**
- [Funcional] Função `fit()` retorna objeto com cargas, comunalidades, variância explicada
- [Qualidade] Tempo de execução < 5s para N=10k, p=50 em CPU
- [Validação] Cargas fatoriais diferem do Lavaan em < 1e-4 nos 3 datasets canônicos (HolzingerSwineford, etc.)
```

Regras para critérios tipados:
- `[Funcional]` é obrigatório sempre.
- `[Qualidade]` é obrigatório se a discovery declarou natureza performance/segurança/compliance.
- `[Validação]` é obrigatório se a discovery declarou oráculo de referência (Onda 3.5.a).
- Critérios `[Validação]` devem ser **numericamente verificáveis** (com tolerância concreta).

**Fase 0 — Fundações (obrigatória em projetos médio/grande):**

Para projetos classificados como média ou grande complexidade, a **primeira fase deve ser uma Fase 0 — Fundações**, criada antes de qualquer fase funcional. Suas tasks típicas incluem:

- Setup de repositório, estrutura de pastas, gerenciador de dependências
- Configuração de testes, CI/CD básico
- Definição de contratos/APIs principais
- Setup do vault Obsidian (já feito pela pm-write-obsidian, mas pode haver tasks de organização)
- **Task obrigatória: materialização dos sub-agentes da Fase 0** (ver Passo 6)
- Setup do oráculo de validação (se aplicável — domínio científico)
- Setup do baseline de benchmark (se aplicável — domínio performance)
- Setup de pipeline de compliance/auditoria (se aplicável — domínio dados sensíveis)
- Setup de modelagem de ameaça inicial (se aplicável — sistemas críticos)

Para projetos pequenos, **não force Fase 0** — pode haver uma única fase de execução.

**Para User Story (quando aplicável):**
- Formato: *"Como [persona], quero [ação], para [resultado]"*
- Ligar a um JTBD da discovery quando possível

**Para Task (sempre o nível mais baixo da hierarquia escolhida):**
- Descrição executável: o que precisa ser feito, com referência a arquivos/sistemas concretos
- Critério(s) de aceite tipado(s)
- Sub-agente/skill sugerido para execução
- **Campos vazios de documentação viva** que a IA executora preencherá:
  - `**Status:** todo` (valores: `todo` / `em andamento` / `bloqueado` / `feito`)
  - `**Resultado:** _(a preencher após execução)_`
  - `**Aprendizados:** _(a preencher após execução)_`
  - `**Artefatos de código:** _(a preencher — repo, branch, commits, PRs, arquivos tocados)_`
  - `**Referências:** _(a preencher — links externos, ADRs criados em [[decisoes/...]], etc.)_`

**Sequenciamento:** numere fases (`fase-00`, `fase-01`, `fase-02`), épicos (`epico-01`), features e tasks de forma estável e ordenada por dependência.

### Passo 6 — Identificação e cronograma do ecossistema de execução

Esta seção tem três sub-passos. Não pule nenhum.

#### 6.1 — Identificar sub-agentes recomendados

Use o catálogo abaixo, **filtrando pelas características reais do projeto** (extraídas da discovery e da rubrica de complexidade). Não despeje a lista inteira — selecione o que faz sentido para *este* projeto e justifique cada um em uma linha.

**Sempre sugerir:**
- `/pm-write-obsidian` — persiste o planejamento no vault.
- `/pm-create-agents` — materializa os sub-agentes definidos abaixo (em fases definidas no Passo 6.3).

**Sugerir se há código:**
- `agente-de-testes` — escreve e revisa testes automatizados, garante cobertura.
- `agente-de-revisao-codigo` — revisa estilo, padrões, code smells.

**Sugerir se domínio = científico (Onda 3.5.a):**
- `agente-de-revisao-estatistica` (ou `-numerica` / `-cientifica` conforme caso) — compara saídas com oráculo de referência declarado na discovery.
- `agente-de-validacao` — orquestra suíte de datasets de validação canônicos.

**Sugerir se domínio = performance (Onda 3.5.b):**
- `agente-de-benchmarking` — roda benchmarks contra baselines e registra evolução.
- `agente-de-profiling` — analisa hotspots de performance.

**Sugerir se domínio = dados sensíveis (Onda 3.5.c):**
- `agente-de-revisao-compliance` — verifica tratamento de PII, logs de auditoria, conformidade regulatória.

**Sugerir se domínio = sistemas críticos (Onda 3.5.d):**
- `agente-de-revisao-seguranca` — analisa código sob lente de threat modeling.

**Sugerir se há UX/interface:**
- `agente-de-revisao-ux` — analisa fluxos, acessibilidade, consistência visual.

**Sugerir se há ML:**
- `agente-de-revisao-ml` — verifica data leakage, métricas adequadas, viés, reprodutibilidade.

**Sugerir se há documentação pública:**
- `agente-de-revisao-docs` — verifica docstrings, exemplos executáveis, referências bibliográficas.

Apresente a lista filtrada ao usuário com justificativa por agente.

#### 6.2 — Selecionar quais materializar

Pergunte: *"Quais destes você quer materializar para este projeto? Pode escolher todos, alguns, ou nenhum agora — pode adicionar depois sob demanda."*

Os **selecionados** vão receber stubs no vault e serão materializados via `/pm-create-agents`. Os **descartados** ficam listados na seção do `agentes/INDEX.md` como "considerados e descartados" com motivo.

#### 6.3 — Definir cronograma de materialização

Para cada agente selecionado, atribua uma **fase de criação** — a fase do plano em que ele será materializado pela primeira vez. Use estas heurísticas:

- **Fase 0** — agentes que serão usados em quase toda task desde o início: agentes de testes, de revisão estatística (se há oráculo), de revisão de compliance (se há dados sensíveis desde o início).
- **Fase N (posterior)** — agentes que dependem de artefatos só existirem em certa fase: agente de benchmarking só após ter código a perfilar; agente de revisão de docs só perto do release.
- **Sob demanda** — agentes que talvez sejam úteis mas não há clareza de quando — marcar como `fase: sob-demanda`.

**Regra de coerência:** valide que cada agente tem fase de criação **<= primeira fase em que será invocado**. Se houver inconsistência, ajuste antes de fechar.

**Adicionar automaticamente** à fase de criação correspondente uma task:

> **Task X.Y — Materializar sub-agentes da Fase N**
> - **Descrição:** Rodar `/pm-create-agents --fase N` e conduzir a especificação dos seguintes agentes: <lista>. Cada agente será criado em `<AGENTS_PATH>/<nome>.md` e seu stub no vault será atualizado para status `ativo`.
> - **Critério de aceite:** [Funcional] Arquivos dos N agentes existem em `<AGENTS_PATH>/`. [Funcional] Stubs em `<vault>/agentes/<nome>.md` têm status `ativo` e campo `implementacao` preenchido.
> - **Sub-agente sugerido:** nenhum (esta task é manual).

Em fases sem agentes a materializar, não adicione essa task.

### Passo 7 — Emitir o documento final no chat

Emita **um único bloco markdown** com o plano completo no formato abaixo. Adapte os níveis hierárquicos conforme a complexidade decidida no Passo 3 — se o projeto é pequeno, omita épicos/features/user stories. Adapte o template de critérios de aceite (tipados ou não) conforme houver natureza especial.

```markdown
# Planning: <nome do projeto>

_Data: <YYYY-MM-DD> · Gerado por pm-planning · Hierarquia: <Fase/Task | Fase/Feature/Task | Fase/Épico/Feature/User Story/Task>_

## Vault & Repo
- **VAULT_PATH:** `<caminho>`
- **AGENTS_PATH:** `<caminho>`
- **Pasta do projeto no vault:** `<VAULT_PATH>/<slug>/`

## Avaliação de complexidade
- Escopo funcional: N — <justificativa>
- Profundidade técnica: N — <justificativa>
- Risco e reversibilidade: N — <justificativa>
- Duração implícita: N — <justificativa>
- Áreas/disciplinas: N — <justificativa>
- **Total: NN → <pequena/média/grande>**

## Estrutura proposta do vault
```
<árvore confirmada no Passo 4>
```

## Visão geral do projeto
- **Problema central:** <1 frase derivada da discovery>
- **Critério de sucesso principal:** <o KPI ou definição de pronto mais importante>
- **Naturezas declaradas:** <lista da discovery, ou 'padrão'>

## Plano

### Fase 00 — Fundações  _(presente em projetos médio/grande)_
**Objetivo:** ...
**Critérios de aceite:**
- [Funcional] ...
- [Qualidade] ...   _(se aplicável)_
**Dependências:** nenhuma (é a fase inicial)
**Sub-agentes sugeridos:** ...

#### Task 00.01 — <título>
- **Descrição:** ...
- **Critérios de aceite:**
  - [Funcional] ...
- **Sub-agente sugerido:** ...
- **Status:** todo
- **Resultado:** _(a preencher)_
- **Aprendizados:** _(a preencher)_
- **Artefatos de código:** _(a preencher)_
- **Referências:** _(a preencher)_

[... outras tasks da Fase 0, incluindo "Materializar sub-agentes da Fase 0" ...]

### Fase 01 — <nome>
**Objetivo:** ...
**Critérios de aceite:** ...
**Dependências:** Fase 00 concluída
**Sub-agentes sugeridos:** ...

#### [Épico 01.01 — <nome>]  (se aplicável)
...

##### [Feature 01.01.01 — <nome>]  (se aplicável)
...

###### [User Story 01.01.01.01]  (se aplicável)
Como <persona>, quero <ação>, para <resultado>.

####### Task 01.01.01.01.01 — <título>
- **Descrição:** ...
- **Critérios de aceite:**
  - [Funcional] ...
  - [Qualidade] ...
  - [Validação] ...
- **Sub-agente sugerido:** ...
- **Status:** todo
- **Resultado:** _(a preencher)_
- **Aprendizados:** _(a preencher)_
- **Artefatos de código:** _(a preencher)_
- **Referências:** _(a preencher)_

[... repetir para demais fases ...]

## Ecossistema de execução — identificado
- **<agente>** — <justificativa em uma linha>
- ...

## Ecossistema de execução — selecionado para materialização

| Sub-agente | Fase de criação | Justificativa |
|---|---|---|
| `agente-de-testes` | Fase 00 | Cobertura obrigatória desde o início |
| `agente-de-revisao-estatistica` | Fase 00 | Oráculo de referência declarado na discovery |
| `agente-de-benchmarking` | Fase 02 | Só faz sentido após existir código a perfilar |
| ... | ... | ... |

**Descartados:** _(lista dos identificados que o usuário escolheu não materializar, com motivo, se houver)_

## Próximos passos
1. Persistir este plano no vault com `/pm-write-obsidian`
2. A `/pm-write-obsidian` criará stubs em `<vault>/agentes/` para os sub-agentes selecionados
3. Iniciar execução pela primeira task da Fase 00 — geralmente é "Materializar sub-agentes da Fase 0" via `/pm-create-agents --fase 0`
4. Em fases subsequentes com agentes marcados para criação, rodar `/pm-create-agents --fase N` como primeira task
5. A cada task concluída, a IA executora atualiza Status/Resultado/Aprendizados/Artefatos/Referências
```

Após o bloco, **pergunte explicitamente** ao usuário se ele quer encadear o próximo passo:

> "Planejamento concluído. Quer seguir agora com `/pm-write-obsidian` para materializar tudo no vault Obsidian, ou prefere encerrar aqui e revisar antes?"

- Se o usuário confirmar: instrua-o a digitar `/pm-write-obsidian` na próxima mensagem. **Não invoque a skill automaticamente** — o usuário precisa disparar o comando para que o Claude Code carregue a skill apropriadamente. O documento de planning emitido acima já está no contexto da conversa e será consumido pela pm-write-obsidian.
- Se o usuário preferir encerrar: agradeça e lembre que para retomar basta rodar `/pm-write-obsidian` com o caminho do .md (caso salve o output em arquivo) ou em uma sessão com este contexto.
- Em qualquer caso, mencione: *"Após persistido no vault, a IA executora pode começar a Fase 00. A primeira task será materializar os sub-agentes daquela fase via `/pm-create-agents --fase 0`."*

## Regras importantes

- **Não grave nada no vault.** Toda persistência é responsabilidade de `/pm-write-obsidian`.
- **Não materialize sub-agentes.** Isso é responsabilidade de `/pm-create-agents`. Aqui apenas identifica, seleciona e agenda.
- **Não invente requisitos** que não estão na discovery. Se algo crítico falta, sinalize como **gap** em uma seção própria do output e sugira voltar à discovery.
- **Critérios de aceite são obrigatórios** em todo nível — não aceite "ficar pronto" como critério.
- **Critérios `[Validação]` exigem tolerância numérica** quando o projeto declarou oráculo. Não aceite "comparar com Lavaan" — exija "diferença absoluta < 1e-4 nas cargas fatoriais em N datasets".
- **Fase 0 é obrigatória** em projetos médio/grande. Não pule. Em projetos pequenos, não force.
- **Cronograma de materialização de agentes deve ser coerente:** agente não pode ter fase de criação > fase em que será usado.
- **Não estime esforço/duração** a menos que o usuário peça explicitamente — o foco é estrutura executável, não cronograma.
- **Não pule confirmações** dos Passos 2, 3, 4 e 6. São pontos de alinhamento explícitos.
- **Idioma:** conduza em português (pt-BR) seguindo o idioma do usuário.
- O documento final deve ser **autocontido** — a IA executora deve conseguir trabalhar lendo só o planning + a task atual, sem precisar de mais contexto.
