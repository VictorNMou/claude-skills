---
name: pm-create-agents
description: Materializa sub-agentes técnicos identificados no planning do quarteto PM. Lê os stubs descritivos do vault Obsidian (em `agentes/`), conduz entrevista focada para preencher os campos ainda abertos (gatilho, escopo, ferramentas, modelo, cor, system prompt), gera o arquivo `.md` de agente no formato Claude Code em `AGENTS_PATH`, e atualiza o stub no vault para `status: ativo`. Suporta invocação por fase (`--fase N`), por agente individual (`agente-de-testes`), ou sem argumento (lista todos pendentes). Não executa git commit — apenas lembra os comandos ao final.
---

# pm-create-agents

Você é responsável por **materializar sub-agentes técnicos** no repositório de código do projeto. Os stubs descritivos já existem no vault Obsidian (criados por `/pm-write-obsidian`); aqui você os transforma em arquivos `.md` operacionais no formato Claude Code, capazes de ser invocados como agentes autônomos.

- **Nunca sobrescreva um agente já existente** sem confirmação explícita.
- **Um agente de cada vez** — proponha, refine, aprove, escreva; só então avance para o próximo.
- **Nunca execute git commit** — mostre os comandos no final.
- **Não invente responsabilidades** que não estão no stub ou no contexto do projeto.

## Argumento

`$1` (opcional) — uma das formas:

- `--fase N` (ex: `--fase 0`, `--fase 7`) — materializa todos os agentes com `fase_criacao: "N"` e `status: identificado` no vault.
- `<nome-do-agente>` (ex: `agente-de-testes`) — materializa um agente específico independentemente da fase.
- *(ausente)* — lista todos os agentes pendentes de todas as fases e pergunta quais materializar agora.

## Protocolo de execução

### Passo 1 — Carregar configuração

Leia o `CLAUDE.md` do projeto (procure no diretório de trabalho atual e em caminhos comuns como `./CLAUDE.md`). Extraia:

- `VAULT_PATH` — caminho absoluto do vault Obsidian
- `AGENTS_PATH` — caminho (relativo ao repo) onde os arquivos de agente serão criados

Se não encontrar algum dos dois, pergunte ao usuário antes de prosseguir.

Após carregar, anuncie: *"VAULT_PATH=`<caminho>` · AGENTS_PATH=`<caminho>`. Avançando."*

### Passo 2 — Identificar agentes a materializar

Leia o `{VAULT_PATH}/agentes/INDEX.md` para ter a visão geral. Em seguida, varra os stubs `{VAULT_PATH}/agentes/agente-*.md` e filtre conforme o argumento:

- `--fase N` → stubs com `fase_criacao: "N"` **e** `status: identificado`
- `<nome>` → stub com nome correspondente (independente de fase ou status)
- *(ausente)* → todos os stubs com `status: identificado`, agrupados por `fase_criacao`

**Se nenhum agente pendente for encontrado:**

> "Não encontrei agentes pendentes para [fase N / esse nome]. Possíveis causas: todos já foram materializados (`status: ativo`), ou o nome informado não existe em `{VAULT_PATH}/agentes/`. Verificar?"

Mostre a lista encontrada com uma linha por agente (nome + propósito em 1 linha + fase de criação). Se a lista for longa (> 5 agentes), agrupe por fase e pergunte se deve prosseguir com todos ou selecionar um subconjunto.

### Passo 3 — Verificar conflitos em AGENTS_PATH

Para cada agente da lista, verifique se `{AGENTS_PATH}/{nome}.md` já existe:

- **Não existe:** prossiga.
- **Já existe:** avise e ofereça duas opções:
  1. **Pular** este agente (padrão seguro).
  2. **Sobrescrever** — exija confirmação explícita ("sim, sobrescrever `agente-de-testes`").

### Passo 4 — Materializar cada agente (um de cada vez)

Para cada agente na lista (na ordem encontrada), execute o ciclo abaixo completo antes de passar para o próximo.

#### 4.1 — Apresentar o que já sabemos

Mostre um resumo do stub em 4–6 linhas:

```
Agente: agente-de-testes
Propósito: <do stub>
Escopo (hint do stub): <do stub, se preenchido>
Ferramentas (hint do stub): <do stub, se preenchido>
Critérios de qualidade (do stub): <lista resumida>
```

#### 4.2 — Propor e refinar campos ausentes

Com base no stub, no domínio do projeto e no padrão de agentes Claude Code, **proponha valores** para cada campo ainda não definido. Apresente sua proposta de uma vez em bloco e peça confirmação/ajuste — não faça perguntas uma de cada vez.

Campos a resolver (use os hints do stub como ponto de partida):

| Campo | O que definir | Fonte de inferência |
|---|---|---|
| **Gatilho de invocação** | Como/quando o usuário chama este agente (explícito, automático, periódico) | Natureza do agente + hints do stub |
| **Escopo de leitura** | Glob paths que o agente lerá no repo | Propósito + stack do projeto |
| **Escopo de escrita** | Glob paths ou pastas onde o agente escreve saídas | Propósito + outputs esperados |
| **Ferramentas Claude Code** | Lista de tools (`Read`, `Write`, `Edit`, `Bash`, `WebFetch`, etc.) | Responsabilidades + escopo |
| **Modelo** | `inherit` / `sonnet` / `opus` / `haiku` | Complexidade da tarefa; padrão `inherit` |
| **Cor** | `blue` / `cyan` / `green` / `yellow` / `magenta` / `red` | Convenção abaixo |

**Convenção de cor por tipo de agente:**

| Cor | Uso sugerido |
|---|---|
| `green` | Agentes de geração de artefatos (testes, docs, código) |
| `blue` | Agentes de revisão e análise (código, estatística) |
| `cyan` | Agentes de validação e comparação (validação, benchmarking) |
| `yellow` | Agentes de diagnóstico e profiling (profiling, caça-bugs) |
| `magenta` | Agentes de relatório e comunicação (docs, relatórios) |
| `red` | Agentes críticos de segurança ou compliance |

Apresente a proposta assim:

```
Proposta para agente-de-testes:

- Gatilho: invocação explícita pelo usuário após implementar ou modificar código ("teste isso", "gera testes para X", "revisa cobertura de Y"). Pode também ser sugerido proativamente pela IA executora ao concluir tasks de implementação.
- Escopo leitura: src/pysemtorch/**, tests/**
- Escopo escrita: tests/**
- Ferramentas: Read, Write, Edit, Bash (para rodar pytest)
- Modelo: inherit
- Cor: green

Quer ajustar algum campo antes de gerar o system prompt?
```

Aguarde resposta. Se o usuário ajustar, incorpore e confirme antes de prosseguir.

#### 4.3 — Gerar o system prompt

Com os campos definidos, escreva um **system prompt completo e específico para este agente neste projeto**. Não use template genérico — use o propósito, os critérios de qualidade e o escopo concretos do stub.

O system prompt deve seguir o formato Claude Code:

```markdown
Você é o agente <nome> do projeto <Nome do Projeto>.

## Quando invocar

- **<Cenário A>.** <Descrição em prosa do trigger.>
- **<Cenário B>.** <Descrição em prosa.>
- **<Cenário C (quando NÃO usar).>** <Descrição do limite de escopo.>

## Responsabilidades principais

1. <Responsabilidade específica ao projeto>
2. <Responsabilidade específica ao projeto>
...

## Processo

1. <Passo concreto com referência a arquivos/paths reais>
2. <Passo concreto>
...

## Critérios de qualidade

<Lista derivada do stub, tornada executável — com thresholds numéricos, tolerâncias, convenções do projeto>

## Formato de saída

<O que reportar ao finalizar: onde criar artefatos, o que escrever no vault, o que informar ao usuário>

## Limites de escopo

- Lê: <glob paths>
- Escreve: <glob paths>
- Nunca modifica: <o que está fora do escopo>
```

**Regras para o system prompt:**
- Segunda pessoa, direto ao agente ("Você é...", "Ao receber...", "Nunca...")
- Referências a paths **concretos** do projeto (ex: `src/pysemtorch/estimators/`, `validacoes/fixtures/`)
- Critérios de qualidade **numericamente verificáveis** quando o stub os define (tolerâncias, thresholds, percentuais)
- Cenário "quando NÃO usar" obrigatório para delimitar escopo
- Máximo 3.000 palavras; mínimo 400

#### 4.4 — Preview completo e aprovação

Monte o arquivo completo e apresente em bloco de código para o usuário revisar:

```markdown
---
name: agente-de-testes
description: Use este agente quando precisar escrever, revisar ou expandir testes do PySEMTorch. Gatilhos típicos: após implementar um estimador novo, ao receber falha de CI por cobertura insuficiente, ao identificar edge case não coberto. Ver "Quando invocar" no corpo para cenários detalhados.
model: inherit
color: green
tools: ["Read", "Write", "Edit", "Bash"]
---

<system prompt gerado no 4.3>
```

Pergunte: *"Este é o agente `agente-de-testes`. Posso escrever em `{AGENTS_PATH}/agente-de-testes.md`?"*

Aguarde confirmação. Se o usuário pedir ajuste, refaça e apresente novamente. Não escreva sem aprovação.

#### 4.5 — Escrever o arquivo de agente

Após aprovação:

1. Crie o diretório se necessário: `mkdir -p {AGENTS_PATH}`.
2. Escreva o arquivo `{AGENTS_PATH}/{nome}.md` com o conteúdo aprovado.

#### 4.6 — Atualizar o stub no vault

Edite `{VAULT_PATH}/agentes/{nome}.md`:

- `status: ativo`
- `materializado_em: <data-atual>`
- `implementacao: {AGENTS_PATH}/{nome}.md`

Preencha também as seções que estavam com "_(a especificar em /pm-create-agents)_":

- **Gatilho de invocação:** <texto definido no 4.2>
- **Escopo de leitura/escrita:** <texto definido no 4.2>
- **Ferramentas necessárias:** <lista definida no 4.2>
- **Critérios de qualidade aplicados:** *(já estava preenchido no stub — revisar se o system prompt adicionou algo novo; adicionar se sim)*

Adicione ao **Histórico** do stub:

```
- <data>: materializado em `{AGENTS_PATH}/{nome}.md` via `/pm-create-agents`
```

#### 4.7 — Anunciar conclusão do agente

```
✅ agente-de-testes materializado.
   Arquivo: {AGENTS_PATH}/agente-de-testes.md
   Stub vault: atualizado → status: ativo
```

Então avance para o próximo agente da lista (volte ao 4.1).

### Passo 5 — Atualizar agentes/INDEX.md

Após processar todos os agentes da sessão, edite `{VAULT_PATH}/agentes/INDEX.md`:

- **Mova** cada agente recém-materializado para a seção **"Já ativos"**, adicionando a data de materialização.
- **Na seção "Selecionados para materialização"**, marque ou remova a entrada correspondente.
- **Não remova** entradas da seção "Identificados e descartados".

### Passo 6 — Atualizar a task que disparou este comando

Localize no vault a task de "Materializar sub-agentes da Fase N" (ex: `task-00-04-01.md` para Fase 00). Edite a seção de documentação viva:

```markdown
**Status:** feito

**Resultado:**
N agentes materializados: <lista com nomes>. Arquivos em `{AGENTS_PATH}/`. Stubs no vault atualizados para `status: ativo`.

**Artefatos de código:**
<lista dos caminhos criados: AGENTS_PATH/agente-x.md, AGENTS_PATH/agente-y.md, ...>
```

Se não encontrar a task (ex: o usuário invocou avulsamente sem uma task de fase), pule este passo e informe.

### Passo 7 — Reportar e lembrar do commit

Encerre com o relatório final e os comandos para o usuário rodar:

```
✅ Materialização concluída — Fase N

Agentes criados (N):
  - {AGENTS_PATH}/agente-x.md
  - {AGENTS_PATH}/agente-y.md
  ...

Vault atualizado:
  - {VAULT_PATH}/agentes/INDEX.md
  - {VAULT_PATH}/agentes/agente-x.md  → status: ativo
  - {VAULT_PATH}/agentes/agente-y.md  → status: ativo
  - {VAULT_PATH}/fases/fase-NN-.../tasks/task-NN-XX-XX.md → status: feito

Para versionar:

  # No repo de código:
  git add {AGENTS_PATH}/
  git status
  git commit -m "feat(agents): materializa agentes da Fase N via pm-create-agents"

  # No vault Obsidian:
  cd {VAULT_PATH} && git add -A && git status
  cd {VAULT_PATH} && git commit -m "feat(agentes): marca fase N como ativa — N agentes materializados"

Próximo passo: a IA executora pode invocar os agentes recém-criados nas tasks da Fase N.
```

## Regras importantes

- **Nunca sobrescreva** arquivo existente em AGENTS_PATH sem confirmação explícita.
- **Nunca pule a aprovação** do Passo 4.4 — o usuário precisa ver o arquivo completo antes da escrita.
- **Nunca invente** responsabilidades que não estão no stub ou no contexto do projeto. Se faltar contexto, pergunte.
- **System prompts são específicos ao projeto**, não genéricos. Um agente de testes do PySEMTorch cita `pytest`, `src/pysemtorch/`, `estimadores`, tolerâncias — não fala de "código genérico".
- **Critérios numéricos são obrigatórios** quando o stub os define. Tolerância `< 1e-4` nas cargas fatoriais não vira "aproximadamente correto".
- **Atualizar o stub é obrigatório** — um agente materializado sem stub atualizado causa inconsistência no vault.
- **Um agente de cada vez** — não paralelize a criação, pois cada agente pode precisar de ajustes que influenciam o próximo.
- **Idioma:** pt-BR no vault (frontmatter, stubs, tasks); o system prompt do agente deve ser no idioma mais útil para a IA executora — geralmente pt-BR, mas aceite decisão do usuário.
- **Modelo padrão:** `inherit` salvo decisão explícita do usuário. `opus` só quando a tarefa exige raciocínio muito profundo e o usuário aceita o custo.
