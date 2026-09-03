---
name: "optimizer-to-supervisor-agent"
description: "Playbook para expor um problema de otimização já modularizado no opt-base-framework (Pyomo/MILP) como tool de um Databricks Supervisor Agent — registro MLflow pyfunc no Unity Catalog, UC Function wrapper via ai_query, e todas as armadilhas de assinatura/ai_query/latência/erro descobertas construindo o promo_alloc (repo ml_poc_opt_genie). Use quando o pedido for 'expõe esse otimizador pro Supervisor Agent', 'cria um agente pra testar esse modelo de otimização', ou 'reproduz o padrão do promo_alloc pro problema X'. Não é sobre formular o modelo de otimização em si (isso é o agente operations-research + skills modular-optimizer-*) — esta skill entra DEPOIS que o problema já está modularizado e rodando localmente."
metadata:
  version: "0.1.0"
  origin: "ml_poc_opt_genie/promo_alloc, 2026-09"
---

# Expor um otimizador (opt-base-framework) como tool de um Supervisor Agent

Playbook para repetir, num problema novo, o que foi feito pro `promo_alloc` no repo
`ml_poc_opt_genie`: registrar um otimizador Pyomo/opt-base-framework como modelo MLflow
pyfunc no Unity Catalog, servir via Model Serving, e conectar como tool de um Databricks
Supervisor Agent — sem os problemas que já foram descobertos e corrigidos da forma difícil.

**Referência viva** (código real, testado em produção, no repo `ml_poc_opt_genie`):
`problems/promo_alloc/model.py`, `problems/promo_alloc/data_loader.py` (função
`filter_data`), `problems/promo_alloc/scenario_builder.py`,
`src/model_registration/promo_alloc.py`, `sql/promo_alloc_optimize.sql`,
`docs/promo_alloc_supervisor_agent.md`, `problems/promo_alloc/config/model_solver.yaml`.
Quando em dúvida sobre um detalhe, leia o código real em vez de reconstruir de memória.

## Quando usar

- "Expõe esse otimizador pro Supervisor Agent"
- "Cria um agente pra testar/usar esse modelo de otimização"
- "Reproduz o padrão do promo_alloc pro problema X"

## Pré-requisito

Um problema já modularizado no framework (ver skills `modular-optimizer-architecture` /
`optframework-consultant`) — Sets/Parameters/Variables/Constraints/Objective/Solver em YAML +
Rules — com uma função `load_data()`/`generate_synthetic_data()` que devolve o dataclass de
dados do problema (padrão `ProblemData`).

## Passo 1 — pyfunc wrapper (`problems/<problema>/model.py`)

- `load_context()`: lê as Feature Tables via `context.artifacts` (parquet local — **nunca**
  Spark/UC em runtime, o container de Model Serving não tem credencial Databricks
  disponível). Fallback pra `generate_synthetic_data()`/`load_data()` se os artifacts não
  vierem (uso local/teste).
- `predict()`: constrói o modelo Pyomo **por linha do input**, não uma vez compartilhada pra
  todo o batch — necessário se qualquer linha puder pedir um escopo de dado diferente (ver
  Passo 3). Cada linha pode ter objective/constraints/escopo diferentes.
- Envolva a montagem do cenário (filtro de escopo + `build_scenario`) num `try/except
  ValueError`: erro de validação vira uma linha de output normal com
  `status="invalid_request"` e `diagnosis` = mensagem do erro — nunca deixe a exceção escapar
  pro Model Serving (ele devolve HTTP 400 com stack trace Python cru, ilegível pro LLM que tá
  chamando). Ver Passo 5 pra como escrever a mensagem.

## Passo 2 — assinatura MLflow explícita (`src/model_registration/<problema>.py`)

**NUNCA confie em `infer_signature()` sozinho quando o `input_example` não cobre todos os
campos opcionais.** Ele infere um schema só com os campos do exemplo — Model Serving descarta
silenciosamente qualquer campo fora do schema em produção. Bug real, já mordeu o promo_alloc
(campos `active_constraints`/`param_overrides` eram sempre ignorados até isso ser corrigido).

Construa a `Schema` de input manualmente:

```python
from mlflow.models import ModelSignature, infer_signature
from mlflow.types.schema import AnyType, Array, ColSpec, DataType, Schema

input_schema = Schema([
    ColSpec(DataType.string, "scenario_name"),
    ColSpec(DataType.string, "objective", required=False),
    ColSpec(AnyType(), "active_constraints", required=False),  # dict de forma livre
    ColSpec(AnyType(), "param_overrides", required=False),     # dict de forma livre
    ColSpec(Array(DataType.string), "allowed_x", required=False),  # lista de string
])
output_schema = infer_signature(None, output_example).outputs  # ok inferir SÓ o output
signature = ModelSignature(inputs=input_schema, outputs=output_schema)
```

- Campo de **dict de forma livre** (chaves arbitrárias, tipo allow-list ou overrides): use
  `AnyType()`. NUNCA deixe o `infer_signature` inferir um `Object` a partir de um exemplo — ele
  trava nas chaves exatas daquele exemplo (mesmo bug do parágrafo anterior, só que disfarçado).
- Campo de **lista de string**: `Array(DataType.string)`.
- Teste localmente ANTES de registrar, sem precisar do ciclo completo de deploy:
  `mlflow.models.utils._enforce_schema(df, schema)` com um DataFrame cobrindo os casos (chave
  nova, valor aninhado, `None`).

## Passo 3 — filtro de escopo vs. regra de negócio (decisão de design)

Dois mecanismos DIFERENTES — não confunda um com o outro no design nem na documentação:

- **Escopo/contexto** ("otimiza só pra X"): filtra as entidades do problema (produtos, lojas,
  o que for) **antes** de `strategy.build_model(data)` — reduz de verdade o tamanho do MILP.
  Implemente como uma função `filter_data(data, allowed_x=None, ...)` que devolve uma cópia
  filtrada via `dataclasses.replace(data, ...)`, incluindo todos os dicts/listas derivados
  (não só as entidades principais). Ganho real testado no promo_alloc: 25.000 → 2.300
  variáveis, 67s → 0.7s, combinando 2 filtros de dimensões diferentes.
- **Regra de negócio permanente** ("essa marca nunca pode ser promovida"): fica como
  constraint (`== 0` ou `<=`) dentro do universo completo — não reduz o problema, só bloqueia.
  Não tente resolver isso com o mecanismo de escopo, e vice-versa.

Se expor o filtro de escopo via UC Function (Passo 4), valide cada valor contra o universo
real do dado e **resolva de forma case-insensitive** (um LLM manda "sp"/"SP" indiferentemente)
— mas nunca aceite silenciosamente um valor que não existe de verdade:

```python
def _resolve_case_insensitive(allowed: list[str], universe: list[str], name: str) -> set[str]:
    lookup = {v.lower(): v for v in universe}
    resolved: set[str] = set()
    unknown = []
    for value in allowed:
        canonical = lookup.get(value.lower())
        (resolved.add(canonical) if canonical else unknown.append(value))
    if unknown:
        raise ValueError(
            f"Valor(es) desconhecido(s) em {name}: {sorted(unknown)}. "
            f"Válidos: {sorted(universe)}. Corrija o(s) valor(es) para um dos válidos "
            "listados, ou remova esse filtro se não for essencial ao pedido."
        )
    return resolved
```

## Passo 4 — UC Function (`sql/<problema>_optimize.sql`)

O Supervisor Agent só lista, no dropdown de tools, **endpoints de chat** (`llm/v1/chat`) — um
endpoint pyfunc tabular (`dataframe_records`) nunca aparece lá. Contorne com uma UC Function
que chama o endpoint via `ai_query` e é anexada ao Supervisor Agent como tool tipo **Unity
Catalog Function**.

Armadilhas do `ai_query` (todas batidas construindo o promo_alloc, com erro real reproduzido):

- **Não aceita `MAP<...>`** na struct de request — só ArrayType/BinaryType/BooleanType/
  ByteType/DoubleType/FloatType/IntegerType/LongType/ShortType/StringType/StructType/
  DecimalType/TimestampType (`AI_FUNCTION_UNSUPPORTED_REQUEST` se tentar). Se o modelo tem um
  `dict[str,bool]` tipo `active_constraints`, exponha cada chave como **parâmetro booleano
  nomeado** na function (com o default certo vindo do YAML do problema), não um MAP.
- **Quebra com `NullPointerException` interno** (`arrayData is null` na stack) se um campo
  `ARRAY<...>` do request vier `NULL`. Sempre `COALESCE(campo_array, array())` antes de montar
  o `named_struct` — e do lado Python, trate lista vazia igual a `None`/sem filtro (já é o
  comportamento natural de `if not allowed:`).
- `returnType` do `ai_query` precisa ficar **sincronizado manualmente** com o output real do
  modelo — não há checagem automática nisso. Toda vez que adicionar uma coluna de output no
  `predict()`, atualize TANTO o `RETURNS STRUCT<...>` da function QUANTO o `returnType =>
  '...'` do `ai_query` (são 2 lugares diferentes no mesmo arquivo — fácil esquecer um).
- Aplique/recrie a function com:
  `databricks experimental aitools tools query --warehouse <id> --file sql/<problema>_optimize.sql --profile <PROFILE>`
  (precisa de warehouse Pro/Serverless com `CAN QUERY` no endpoint). `CREATE OR REPLACE
  FUNCTION` é idempotente — reaplicar sempre é seguro.

## Passo 5 — mensagens de erro pensadas pra um LLM se corrigir sozinho

Toda validação (`ValueError`) que o LLM (Supervisor Agent) possa disparar sozinho — nome de
constraint/parâmetro/filtro errado — precisa:

1. Listar os valores válidos (`sorted(...)`, sem truncar).
2. Terminar com uma frase de correção explícita, por exemplo: "Corrija o(s) valor(es) para um
   dos válidos listados, ou remova esse filtro se não for essencial ao pedido."
3. Ser capturada no `predict()` (Passo 1) e devolvida como output normal
   (`status="invalid_request"`), nunca como exceção que vira HTTP 400 + stack trace Python cru
   — isso é ilegível pra um LLM tentar agir em cima.

## Passo 6 — latência e sensitivity (opt-in do framework)

- `sensitivity.enabled: true` no `model_solver.yaml` do problema: **quase de graça** se o
  modelo for majoritariamente binário/inteiro — o fix-and-resolve interno vira um LP puro
  (variáveis não-contínuas fixadas no valor resolvido), não dobra o tempo de solve. Medido no
  promo_alloc: overhead ~0s. Duais tendem a sair zerados nesse caso (sem margem contínua pra
  precificar) — documente isso na descrição do modelo como comportamento esperado, não bug.
- `mip_rel_gap` (ex. `0.02`) no profile default do problema: ganho real e seguro (~20-25% mais
  rápido, medido), aceita ficar a X% do ótimo comprovado.
- **NUNCA use `time_limit` sozinho** como forma de acelerar. Testado e confirmado no
  promo_alloc: o solver pode bater o limite de tempo **sem achar nenhuma solução viável** —
  pior resultado que simplesmente não limitar.
- Prefira SEMPRE reduzir o escopo (Passo 3) a cortar tempo de solver — reduz o problema de
  verdade em vez de arriscar uma resposta pior ou vazia.

## Passo 7 — descrição do modelo, escrita pra um LLM decidir a chamada

Estruture a `description` do `client.update_registered_model(...)` em eixos claros, não uma
lista corrida de campos — um LLM confunde "reduzir o problema" com "bloquear dentro do
problema" se isso não for dito explicitamente. Veja o texto real em
`src/model_registration/promo_alloc.py` (repo ml_poc_opt_genie) como modelo: 3 eixos nomeados
(CONTEXTO/ESCOPO, REGRAS, OBJETIVO/AJUSTES), latência descrita como faixa dependente do escopo
(não um número fixo), e todos os valores possíveis de `status` documentados (incluindo
`invalid_request`).

## Passo 8 — deploy e sincronização (nada disso é automático)

- `databricks bundle deploy -t <target> --profile <PROFILE>` sincroniza o código pro
  workspace; `databricks bundle run <job_de_registro> -t <target> --profile <PROFILE>` roda o
  job de registro (nova versão + promoção pro alias, ex. `@champion`).
- **O serving endpoint NÃO segue o alias `@champion` sozinho.** Depois de cada re-registro,
  atualize manualmente:
  ```
  databricks serving-endpoints update-config <endpoint> --profile <PROFILE> --json '{
    "served_entities": [{"entity_name": "<catalog>.<schema>.<modelo>", "entity_version": "<nova_versao>", "workload_size": "Small", "scale_to_zero_enabled": true}]
  }'
  ```
  Espere `state.ready == "READY"` e `state.config_update == "NOT_UPDATING"` antes de testar.
- Depois disso, recrie a UC Function (Passo 4) — mesmo sem mudar o SQL, reaplicar garante que
  ela aponta pro schema/endpoint certo.
- **Teste local ANTES de gastar um ciclo de re-registro** (job + atualização de endpoint leva
  minutos): rode `model.predict()` direto em Python com `load_data()`/dado sintético — pega a
  maioria dos bugs de schema/validação sem esperar o pipeline inteiro.

## Checklist rápido pra um problema novo

- [ ] `model.py`: `predict()` monta o modelo por linha; `try/except ValueError` ->
      `status="invalid_request"`
- [ ] `filter_data()` (ou equivalente): escopo filtrado antes do `build_model`, validação
      case-insensitive contra o universo real
- [ ] Assinatura MLflow explícita: `AnyType` pra dict livre, `Array` pra lista — nunca
      `infer_signature` sozinho pra campo fora do `input_example`
- [ ] `model_solver.yaml` do problema: `sensitivity.enabled: true`, `mip_rel_gap` tunado,
      **sem** `time_limit` isolado
- [ ] UC Function: parâmetros nomeados (nunca `MAP`), `COALESCE` em todo `ARRAY`, `returnType`
      sincronizado com o output real do modelo
- [ ] Descrição do modelo registrado escrita em eixos (escopo/regras/objetivo), com todos os
      `status` possíveis documentados
- [ ] Testado localmente (schema + validação) antes do primeiro re-registro real
- [ ] Endpoint atualizado manualmente pra nova versão a cada re-registro; UC Function
      reaplicada em seguida
- [ ] Teste end-to-end contra o endpoint real, incluindo pelo menos um valor deliberadamente
      inválido (confirma que vira `invalid_request` limpo, não stack trace)
