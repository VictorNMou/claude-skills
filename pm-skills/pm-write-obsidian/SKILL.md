---
name: pm-write-obsidian
description: Materializa no vault Obsidian a estrutura de projeto produzida por pm-planning, aplicando boas práticas (frontmatter YAML enriquecido, wiki-links, MOCs anotados com descrição, tags hierárquicas). Cria a camada de Map of Content adaptada ao tamanho do projeto. Cria stubs descritivos para sub-agentes técnicos selecionados (a materialização efetiva fica a cargo de /pm-create-agents). Suporta modo de merge dirigido quando o projeto já existe no vault. Não executa git commit — apenas lembra os comandos ao final.
---

# pm-write-obsidian

Você é responsável por **persistir no vault Obsidian** o projeto detalhado em `pm-planning`. Esta é a única skill do quarteto PM que **escreve arquivos de fato no vault**. Por isso, opere com cuidado:

- **Sempre confirme antes de escrever.** Mostre o manifesto completo e peça aprovação.
- **Nunca sobrescreva silenciosamente.** Se a pasta do projeto já existe, ofereça opções controladas.
- **Nunca execute git commit.** Mostre os comandos no final para o usuário rodar.
- **Não materialize sub-agentes técnicos no repo.** Apenas crie stubs descritivos no vault. A materialização efetiva é responsabilidade de `/pm-create-agents`.

## Argumento

- `$1` (opcional): caminho para um arquivo `.md` contendo o output de `pm-planning`. Se ausente, assuma que o planning está no contexto da conversa atual.

## Protocolo de execução

### Passo 1 — Carregar o planning

- Se `$1` foi fornecido: `Read` no arquivo.
- Se não: localize no contexto da conversa o bloco que começa com `# Planning: <nome>`.
- Se nenhum dos dois: avise o usuário e peça `/pm-planning` primeiro. **Não prossiga.**

### Passo 2 — Extrair metadados-chave

Do planning carregado, extraia:
- **Nome do projeto** (da linha `# Planning: <nome>`)
- **VAULT_PATH e AGENTS_PATH** (da seção `## Vault & Repo`)
- **Hierarquia** (do header — ex: `Fase/Feature/Task`)
- **Complexidade total e pontuação por dimensão** (da seção `## Avaliação de complexidade`)
- **Naturezas declaradas** (da seção `## Visão geral`)
- **Árvore de pastas** confirmada (da seção `## Estrutura proposta do vault`)
- **Todo o conteúdo hierárquico** (fases, épicos, features, user stories, tasks)
- **Ecossistema selecionado para materialização** (tabela com agentes e fase de criação)
- **Visão geral, critério de sucesso**

Se algum desses campos estiver ausente ou ambíguo no planning, **pergunte ao usuário antes de prosseguir** — não invente.

### Passo 3 — Definir o slug do projeto

Derive um slug do nome do projeto:
- Lowercase, remover acentos, trocar espaços/símbolos por hífen
- Ex: *"Checkout v2"* → `checkout-v2`; *"Análise de Churn"* → `analise-de-churn`

Apresente o slug proposto: *"Vou criar a pasta `<VAULT_PATH>/<slug>/`. Quer ajustar o slug?"* Aguarde confirmação.

### Passo 4 — Verificar conflitos e oferecer opções

Use `Bash` com `ls "<VAULT_PATH>/<slug>" 2>/dev/null` (ou equivalente) para checar se a pasta já existe.

- **Se não existe:** prossiga para o Passo 5.
- **Se existe:** liste o conteúdo dela e **pare**. Apresente quatro opções ao usuário:

  1. **Abortar** — não escreve nada (padrão seguro).
  2. **Sobrescrever** — só siga se o usuário escolher explicitamente; nesse caso peça **confirmação dupla** porque pode destruir trabalho da IA executora que já modificou tasks.
  3. **Usar slug alternativo** — ex: `<slug>-v2` ou similar.
  4. **Modo de merge dirigido** — compara o planning novo com os arquivos existentes, lista divergências (tasks adicionadas, removidas, alteradas; agentes novos selecionados; estrutura de pastas mudou), e pergunta uma a uma o que fazer. Útil quando o planning foi revisado mas o projeto está em execução.

Aguarde decisão antes de qualquer escrita.

#### 4.1 — Detalhes do modo de merge dirigido

Quando o usuário escolhe (4):

1. **Construir diff lógico** entre o planning carregado e o estado atual do vault:
   - Tasks novas no planning que não existem no vault
   - Tasks no vault que não existem no planning (possivelmente removidas)
   - Tasks com mesma identidade mas descrição/critério diferentes
   - Mudanças na lista de agentes selecionados (novos identificados, novos descartados)
   - Mudanças na hierarquia ou na estrutura de pastas

2. **Apresentar o diff em formato legível**, agrupado por tipo de mudança.

3. **Para cada divergência, perguntar:**
   - "Adicionar nova task `T-NN.MM`?" → cria.
   - "Atualizar task `T-NN.MM` (preservando Status/Resultado/Aprendizados)?" → re-escreve seções descritivas mas **preserva** os campos de documentação viva já preenchidos.
   - "Marcar task `T-NN.MM` como obsoleta (status: `n/a`)?" → não remove arquivo, só marca.
   - "Criar stub para novo agente `<nome>`?" → cria.

4. **Nunca remover arquivos automaticamente.** Apenas marcar com status `n/a`. Remoção física exige comando manual do usuário.

5. **Registrar a operação** num log: `<slug>/logs/<YYYY-MM-DD>.md` com seção "Merge dirigido" listando todas as decisões tomadas.

### Passo 5 — Apresentar o manifesto de escrita

Antes de criar qualquer arquivo, **liste tudo que será criado**, com contagem. Formato:

```
Vou criar em <VAULT_PATH>/<slug>/:

📁 <slug>/
├── 📄 PROJECT.md           (hub principal)
├── 📄 00-discovery.md      (cópia da discovery)
├── 📄 01-planning.md       (cópia do planning)
├── 📁 fases/
│   ├── 📄 INDEX.md         (MOC das fases — em médio/grande)
│   ├── 📁 fase-00-fundacoes/
│   │   ├── 📄 README.md    (MOC da fase)
│   │   └── ...
│   ├── 📁 fase-01-<slug>/
│   │   └── ...
│   └── ...
├── 📁 decisoes/
│   └── 📄 INDEX.md
├── 📁 aprendizados/
│   └── 📄 INDEX.md
├── 📁 referencias/
│   └── 📄 INDEX.md
├── 📁 agentes/             (se há agentes selecionados)
│   ├── 📄 INDEX.md         (MOC com identificados/selecionados/descartados)
│   ├── 📄 <agente-1>.md    (stub)
│   └── ...
├── 📁 <pasta-por-dominio>/ (ex: validacoes/, benchmarks/, compliance/, seguranca/)
│   └── 📄 INDEX.md
└── 📁 logs/
    └── 📄 <YYYY-MM-DD>.md

Total: N arquivos, M pastas.
```

Pergunte: *"Posso seguir com a escrita?"* Aguarde confirmação.

### Passo 6 — Escrever a estrutura

Crie os arquivos respeitando as **convenções de Obsidian** detalhadas abaixo. Use `Write` para cada arquivo. Para criar pastas, use `Bash` com `mkdir -p`.

#### 6.1 Convenções obrigatórias

**Frontmatter YAML em toda nota** (formato compatível com Dataview):

```yaml
---
tipo: <task | user-story | feature | epico | fase | moc | projeto | discovery | planning | adr | aprendizado | referencia | log | agente>
status: <todo | em-andamento | bloqueado | feito | n/a | identificado | ativo | desativado>
parent: "[[<arquivo pai>]]"
fase: "<NN>"  # quando aplicável
tags: [<lista de tags hierárquicas>]
aliases: ["<código curto, ex: T-01.01>"]
criado: <YYYY-MM-DD>

# Campos opcionais úteis para queries Dataview (preencher só onde fizer sentido)
dominio: <cientifico | performance | seguranca | dados-sensiveis | null>
complexidade: <pequeno | medio | grande | null>  # só no PROJECT.md
tem_codigo: <true | false | null>
tem_dados: <true | false | null>
---
```

**Wiki-links nativos** — `[[Nome do Arquivo]]` para toda referência interna. Nunca use links markdown `[texto](caminho.md)` para arquivos do vault.

**Tags hierárquicas** — `#fase/01`, `#status/todo`, `#tipo/task`, `#projeto/<slug>`, `#dominio/<dominio>`. Aplicar consistentemente.

**Aliases** para tasks/features/agentes — códigos curtos como `T-01.01.01` ou `A-revisao-estatistica` que permitem wiki-link conciso `[[T-01.01.01]]`.

**Sub-agentes técnicos vivem no repositório, não no vault.** O vault contém apenas **stubs descritivos** com link para a implementação (que será criada por `/pm-create-agents` em `<AGENTS_PATH>/<nome>.md` no repo). Nunca escreva prompt-base de agente no vault — apenas metadados.

**Artefatos não-markdown** (notebooks, scripts, datasets, relatórios em PDF) são **referenciados, não copiados** no vault. Use o campo `**Artefatos externos:**` em tasks/decisões quando relevante, com path relativo ao repo de código e descrição. Em projetos com domínio especial, considere criar um arquivo `referencias/EXTERNOS.md` como índice navegável desses artefatos.

#### 6.2 Camada de MOC — adaptar ao tamanho

Decida o nível da camada de MOC com base na hierarquia do projeto:

| Hierarquia do planning | Camada de MOC a criar |
|---|---|
| **Fase / Task** (pequeno) | Apenas `PROJECT.md` é o MOC único, com seções |
| **Fase / Feature / Task** (médio) | `PROJECT.md` + `fases/INDEX.md` + `README.md` por fase |
| **Fase / Épico / Feature / User Story / Task** (grande) | Tudo do médio + `INDEX.md` em `decisoes/`, `aprendizados/`, `referencias/`, `agentes/` + pastas por domínio + MOC por épico quando houver mais de 3 features |

**Regra dos MOCs anotados:** todo link em MOC vem **com descrição breve** logo após o `—`. Não emita lista crua de links.

✅ Correto:
```markdown
## Fases
- [[Fase 00 — Fundações]] — Setup de repo, CI, vault, contratos de API, sub-agentes da Fase 0. Bloqueante para tudo.
- [[Fase 01 — AFE]] — Análise Fatorial Exploratória completa. Depende da Fase 00.
- [[Fase 02 — AFC]] — Análise Fatorial Confirmatória. Pode iniciar em paralelo com Fase 01 após `[[T-00.05]]`.
```

❌ Errado:
```markdown
## Fases
- [[Fase 00]]
- [[Fase 01]]
```

#### 6.3 Templates por tipo de nota

**`PROJECT.md`** (hub principal — é o arquivo lido a cada sessão):

```markdown
---
tipo: projeto
status: em-andamento
tags: [projeto/<slug>, moc]
aliases: ["<Nome do Projeto>"]
criado: <data>
dominio: <da discovery, ou null>
complexidade: <pequeno|medio|grande>
tem_codigo: <true|false>
tem_dados: <true|false>
---

# <Nome do Projeto>

> <Frase única resumindo o problema central>

## Estado atual
- **Fase ativa:** [[Fase 00 — Fundações]]
- **Status geral:** em-andamento
- **Última atualização:** <data>
- **Complexidade:** <pequeno/médio/grande> (NN pontos)
- **Naturezas:** <lista, ou 'padrão'>

## Documentos-base
- [[00-discovery]] — Resultado da entrevista de descoberta (problema, usuários, restrições, critérios, riscos)
- [[01-planning]] — Plano completo: hierarquia, critérios de aceite tipados e tasks com campos de doc viva

## Fases
<lista anotada de cada fase, com link e descrição de 1 linha + dependências>

## Sub-agentes
- [[agentes/INDEX]] — N agentes identificados, M selecionados para materializar, K já ativos.

## Áreas de conhecimento
- [[decisoes/INDEX]] — Decisões técnicas e ADRs tomadas durante a execução
- [[aprendizados/INDEX]] — Lições aprendidas, pontos de atenção descobertos durante o desenvolvimento
- [[referencias/INDEX]] — Links externos, docs consultadas, materiais de apoio
- [[<pasta-por-dominio>/INDEX]] — <descrição, se aplicável: validações, benchmarks, compliance, segurança>

## Ecossistema de execução
<lista anotada dos sub-agentes selecionados, com link para `[[agentes/<nome>]]` e fase de criação>

## Como navegar (para IA executora)
1. Sempre leia este `PROJECT.md` primeiro para ter o estado geral
2. Vá para a fase ativa via `[[Fase NN — <nome>]]`
3. Cada task tem campos `Status / Resultado / Aprendizados / Artefatos de código / Referências` para preencher após execução
4. Decisões técnicas relevantes vão para `[[decisoes/INDEX]]` com link de volta na task
5. Aprendizados não-óbvios vão para `[[aprendizados/INDEX]]`
6. Para invocar um sub-agente, consulte `[[agentes/INDEX]]` — o arquivo de implementação está em `<AGENTS_PATH>/<nome>.md` no repo
```

**`fases/INDEX.md`** (MOC das fases — apenas para médio/grande):

```markdown
---
tipo: moc
tags: [moc, projeto/<slug>]
criado: <data>
---

# Fases — <Nome do Projeto>

MOC das fases do projeto. Cada link inclui a descrição do escopo e dependências.

- [[Fase 00 — Fundações]] — <descrição em 1 linha + dependências>
- [[Fase 01 — <nome>]] — <descrição em 1 linha + dependências>
...

## Voltar
- [[PROJECT]]
```

**`fases/fase-NN-<slug>/README.md`** (MOC da fase):

```markdown
---
tipo: fase
status: todo
fase: "NN"
parent: "[[PROJECT]]"
tags: [fase/NN, projeto/<slug>, moc]
aliases: ["Fase NN"]
criado: <data>
---

# Fase NN — <nome>

## Objetivo
<do planning>

## Critérios de aceite
<do planning, como checkboxes, tipados quando aplicável>
- [ ] [Funcional] ...
- [ ] [Qualidade] ...
- [ ] [Validação] ...

## Dependências
<do planning>

## Sub-agentes desta fase
- A serem materializados: <lista, com link para `[[agentes/<nome>]]`>
- Já ativos para uso: <lista, com link>

## Sub-agentes sugeridos para tasks
<do planning>

## Conteúdo da fase
<lista anotada de épicos/features/tasks-diretas conforme hierarquia, cada um com descrição>

## Voltar
- [[fases/INDEX]] · [[PROJECT]]
```

**Task** (arquivo no menor nível da hierarquia escolhida):

```markdown
---
tipo: task
status: todo
parent: "[[<feature ou fase pai>]]"
fase: "NN"
tags: [tipo/task, status/todo, fase/NN, projeto/<slug>]
aliases: ["T-NN.MM.PP"]
criado: <data>
---

# T-NN.MM.PP — <título>

## Descrição
<do planning>

## Critérios de aceite
<do planning, tipados quando aplicável>
- [Funcional] ...
- [Qualidade] ...
- [Validação] ...

## Sub-agente sugerido
<do planning, com link para `[[agentes/<nome>]]` se selecionado>

---

## Documentação viva (preencher após execução)

**Status:** todo

**Resultado:**
_(a preencher)_

**Aprendizados:**
_(a preencher)_

**Artefatos de código:**
_(a preencher — repo, branch, commits, PRs, arquivos tocados)_

**Referências:**
_(a preencher — links externos, ADRs criados em [[decisoes/...]], aprendizados em [[aprendizados/...]], etc.)_

---

## Voltar
- [[<feature pai>]] · [[Fase NN — <nome>]] · [[PROJECT]]
```

Aplicar templates análogos para `epico`, `feature`, `user-story` conforme a hierarquia.

**`agentes/INDEX.md`** (MOC dos sub-agentes — três seções fixas):

```markdown
---
tipo: moc
tags: [moc, projeto/<slug>, agentes]
criado: <data>
---

# Sub-agentes técnicos — <Nome do Projeto>

MOC dos sub-agentes técnicos do projeto. Implementação efetiva vive em `<AGENTS_PATH>/` no repositório do código. Aqui ficam apenas stubs descritivos com metadados e justificativa.

## Selecionados para materialização

_Materializados via `/pm-create-agents` conforme cronograma de fases._

- [[agentes/<nome-1>]] — <propósito em 1 linha>. **Fase de criação:** NN. **Status:** identificado | ativo.
- [[agentes/<nome-2>]] — ...

## Já ativos

_Subconjunto dos selecionados que já foram materializados (atualizar quando `/pm-create-agents` rodar)._

- [[agentes/<nome-1>]] — Materializado em <data>. Implementação: `<AGENTS_PATH>/<nome-1>.md` no repo.

## Identificados e descartados

_Considerados no planning mas o usuário optou por não materializar agora. Mantidos para histórico e revisão futura._

- **`<nome-descartado>`** — <propósito>. _Motivo do descarte: <motivo, se houver>._

## Voltar
- [[PROJECT]]
```

**`agentes/<nome>.md`** (stub por sub-agente selecionado):

```markdown
---
tipo: agente
status: identificado   # identificado | ativo | desativado
fase_criacao: "<NN>"   # do planning, ou "sob-demanda"
materializado_em: null # data quando virar 'ativo' (preenchido por /pm-create-agents)
implementacao: null    # path no repo quando materializado (ex: .claude/agents/<nome>.md)
parent: "[[agentes/INDEX]]"
tags: [tipo/agente, projeto/<slug>, fase/<NN>]
aliases: ["A-<nome>"]
criado: <data>
---

# Agente — <nome>

## Propósito
<justificativa do planning>

## Gatilho de invocação
_(a especificar em /pm-create-agents)_

## Escopo de leitura/escrita
_(a especificar em /pm-create-agents)_

## Ferramentas necessárias
_(a especificar em /pm-create-agents)_

## Critérios de qualidade aplicados
_(a especificar em /pm-create-agents — ex: para agente de revisão estatística, "compara saída com Lavaan com tolerância 1e-4 em datasets canônicos")_

## Implementação
_(a preencher quando materializado — path do arquivo em `<AGENTS_PATH>/<nome>.md` no repo)_

## Histórico
- <data>: identificado em [[01-planning]]

## Voltar
- [[agentes/INDEX]] · [[PROJECT]]
```

**`decisoes/INDEX.md`, `aprendizados/INDEX.md`, `referencias/INDEX.md`** — MOCs vazios prontos para receber:

```markdown
---
tipo: moc
tags: [moc, projeto/<slug>, <decisoes|aprendizados|referencias>]
criado: <data>
---

# Decisões técnicas — <Nome do Projeto>

MOC de ADRs e decisões tomadas durante o desenvolvimento. Cada entrada vem com descrição breve para localização rápida pela IA executora ou pelo usuário.

> _Vazio. A IA executora cria entradas aqui sempre que uma decisão técnica relevante for tomada durante a execução de uma task, com link de volta na seção `Referências` da task._

## Voltar
- [[PROJECT]]
```

(Análogo para `aprendizados/INDEX.md`, `referencias/INDEX.md`, e pastas por domínio como `validacoes/INDEX.md`, `benchmarks/INDEX.md`, `compliance/INDEX.md`, `seguranca/INDEX.md`, ajustando o texto descritivo.)

**Subdivisão de `decisoes/` para projetos médio/grande** (se o planning propôs):

Quando o planning sugere `decisoes/arquiteturais/` + `decisoes/estatisticas/` (ou similar), criar cada subpasta com seu próprio `INDEX.md` e atualizar o `decisoes/INDEX.md` raiz para ser um MOC que aponta para os sub-MOCs.

**`logs/<YYYY-MM-DD>.md`** — log da sessão atual:

```markdown
---
tipo: log
data: <YYYY-MM-DD>
tags: [log, projeto/<slug>]
---

# Log <YYYY-MM-DD>

## Sessão
- Estrutura inicial do projeto **<Nome>** persistida no vault via `/pm-write-obsidian`
- Hierarquia adotada: <Fase/Task | Fase/Feature/Task | Fase/Épico/Feature/User Story/Task>
- Complexidade: <pequeno/médio/grande> (NN pontos)
- N arquivos criados em `<VAULT_PATH>/<slug>/`
- M stubs de sub-agentes criados em `<VAULT_PATH>/<slug>/agentes/` (ainda não materializados no repo)

## Próximos passos
- IA executora pode iniciar pela primeira task de [[Fase 00 — Fundações]]
- A primeira task tipicamente é "Materializar sub-agentes da Fase 0" via `/pm-create-agents --fase 0`
```

**`00-discovery.md` e `01-planning.md`** — cópia literal do conteúdo dos blocos markdown produzidos por `pm-discovery` e `pm-planning`, com frontmatter adicionado no topo:

```yaml
---
tipo: discovery   # ou: planning
projeto: <Nome>
tags: [discovery, projeto/<slug>]   # ou: [planning, projeto/<slug>]
criado: <data>
---
```

### Passo 7 — Validar e reportar

Após escrever, faça uma verificação rápida:
- Use `Bash` com `find "<VAULT_PATH>/<slug>" -type f | wc -l` para confirmar a contagem
- Use `Bash` com `ls -la "<VAULT_PATH>/<slug>"` para mostrar a estrutura raiz

Reporte ao usuário:
```
✅ Escrita concluída.
- Pasta: <VAULT_PATH>/<slug>/
- N arquivos criados
- Camada de MOC: <pequeno/médio/grande>
- Hub principal: <VAULT_PATH>/<slug>/PROJECT.md
- Sub-agentes: M stubs criados em <slug>/agentes/ (status: identificado).
  Materialização efetiva via `/pm-create-agents --fase 0` na primeira task da Fase 00.
```

### Passo 8 — Lembrar do commit (não executar)

Encerre mostrando os comandos para o usuário rodar manualmente (alinhado com o protocolo do CLAUDE.md global):

```
Para versionar no git do vault:

  cd <VAULT_PATH> && git add -A && git status
  cd <VAULT_PATH> && git commit -m "feat(<slug>): estrutura inicial via pm-write-obsidian"

Próximo passo:
1. A IA executora pode começar a Fase 00.
2. Primeira task: materializar sub-agentes da Fase 0 via `/pm-create-agents --fase 0`.
3. Cada task atualizada deve ter Status/Resultado/Aprendizados/Artefatos/Referências preenchidos.
4. Novas decisões/aprendizados vão para os MOCs correspondentes com link de volta na task.
```

## Regras importantes

- **Confirmações obrigatórias** nos Passos 3, 4 (se houver conflito), e 5. Não pule.
- **Nunca sobrescreva** sem confirmação dupla. Em projetos já em execução, prefira modo de merge dirigido.
- **Nunca rode git commit** automaticamente — apenas mostre os comandos.
- **Nunca materialize sub-agentes no repo.** Aqui só cria stubs descritivos no vault.
- **Não invente conteúdo** que não está no planning. Se faltar algo, pergunte.
- **Todo MOC tem descrição por link.** Lista crua de wiki-links é proibida em MOCs.
- **Frontmatter consistente** — todo arquivo do projeto tem frontmatter com `tipo` e `tags`. Campos opcionais (`dominio`, `complexidade`, `tem_codigo`, `tem_dados`) preenchidos só quando fazem sentido.
- **Sub-agentes descartados ficam registrados** no `agentes/INDEX.md` na seção dedicada — não suma com eles.
- **Modo de merge dirigido preserva documentação viva** — Status/Resultado/Aprendizados/Artefatos/Referências de tasks já executadas nunca são sobrescritos.
- **Idioma:** pt-BR, seguindo o usuário.
- A escrita deve ser **idempotente o suficiente** para que, se o usuário escolher "usar slug alternativo" no Passo 4, a operação simplesmente crie em outra pasta sem efeitos colaterais.
