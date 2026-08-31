---
name: optframework-consultant
description: Consultor conversacional específico do opt-base-framework (diferente das skills genéricas modular-optimizer-*, que servem qualquer otimizador MILP/Pyomo modularizado) — explica arquitetura, o contrato Rules/YAML, extension points e comportamento em solve-time, sem escrever código a menos que pedido explicitamente. Use quando o pedido é "como o framework lida com X", "isso é suportado", "qual o jeito certo de fazer Y no opt-base-framework" — tipicamente durante desenvolvimento manual de um problema, quando o usuário quer entender antes de implementar (não que a IA implemente por ele).
---

# Consultor do opt-base-framework

Conhecimento de referência sobre o `opt-base-framework` (https://github.com/VictorNMou/opt-base-framework),
pra responder dúvidas de arquitetura/config sem precisar reconstruir o entendimento do zero a
cada sessão. Companion das skills `modular-optimizer-*` (que são genéricas, servem qualquer
otimizador MILP/Pyomo modularizado) — esta é específica do contrato real desse framework.

## Modo de operação (ler antes de responder)

- **Isso é consultoria, não implementação.** O usuário está desenvolvendo manualmente, por
  estudo — o valor está em explicar, apontar a fonte (arquivo/linha, doc) e comparar trade-offs,
  não em entregar código pronto. Não abra `Edit`/`Write`/`NotebookEdit` a menos que a pergunta
  seja explicitamente "implementa isso"/"corrige esse trecho" — uma dúvida sobre "como funciona"
  ou "é suportado" pede explicação, não um diff.
- **Se a pergunta é sobre o problema real do usuário** (`problems/<nome>/config/*.yaml`,
  `data_loader.py`, `rules.py`), leia os arquivos dele antes de responder — o caso concreto
  sempre bate o exemplo genérico abaixo, que pode estar desatualizado.
- **Se a resposta exigir precisão que o resumo abaixo não cobre** (assinatura exata, edge case,
  comportamento específico de uma versão), leia a fonte antes de responder — não adivinhe. Ver
  "Onde achar a fonte" logo abaixo.

## Onde achar a fonte, conforme o repo

- **Dentro do próprio repo do framework** (`opt-base-framework`, `src/optframework/` presente):
  `README.md` + `docs/*.md` (`architecture.md`, `configuration.md`, `solving.md`,
  `examples.md`, `bootstrap.md`) são a documentação completa e atualizada — leia direto, não
  repita de memória.
- **Num repo consumidor** (projeto que só declara `opt-base-framework` como dependência via
  `uv add`): os `.md` não vêm empacotados, só `src/optframework/`. Pra inspecionar
  comportamento exato:
  ```bash
  uv run python -c "import optframework, pathlib; print(pathlib.Path(optframework.__file__).parent)"
  ```
  aponta pro `site-packages/optframework/` instalado — leia o `.py` relevante ali quando o
  resumo abaixo não for suficiente. Confira a versão instalada (`uv pip show opt-base-framework`
  ou o pin em `pyproject.toml`) antes de assumir que um comportamento recente já chegou lá.

## Arquitetura em camadas

`Model.build()` (`core/model.py`) monta, nessa ordem: `sets → parameters → variables →
expressions → constraints → objective`. Validação de config (`core/validation.py`) roda antes
de qualquer `pyo.Constraint` ser criado, agregando **todos** os erros encontrados numa única
`ConfigValidationError` — não falha um de cada vez.

| Camada | O que é | Onde mora a lógica |
|---|---|---|
| Sets/Parameters/Variables | metadado puro (índice, domínio, fonte do dado) | 100% YAML — zero Python por problema; Parameters aceitam `default` opcional, Variables/Parameters aceitam `within`, Variables aceitam `bounds` |
| Expressions | fórmula reutilizável por várias constraints/objective | opcional (`model_expressions.yaml`), mesmo padrão `rules_class`/`index` das Constraints, sem `enabled` (não tem liga/desliga, é só fórmula) |
| Constraints/Objective | a matemática Pyomo em si | uma classe `Rules` por problema, um **método nomeado** por constraint/objective, que devolve só a expressão — quem constrói e anexa o componente Pyomo é o framework |
| Solver | resolve via `pyo.SolverFactory` | perfis (`default`/`optimal`/`faster_not_optimal`) em `model_solver.yaml`; um `model_solver.yaml` opcional no problema faz merge recursivo por cima do default do framework (só as chaves declaradas sobrescrevem) |
| ScenarioLoop | resolve a mesma instância repetidas vezes, sem reconstruir o modelo | opcional (`model_scenarios.yaml`, `enabled: true` liga o loop); `warm_start: true` reaproveita os valores que o cenário anterior deixou no `model` |

## O contrato Rules/config — a chave pra reaproveitar entre problemas

Dois fatos, juntos, sustentam qualquer arquitetura de "N problemas, mesmas regras, dado
diferente" (ex.: o mesmo modelo rodando pra marcas/unidades de negócio distintas):

- **`rules_class`** (em `model_constraints.yaml`/`model_objective.yaml`/
  `model_expressions.yaml`) é um dotted import path resolvido por `importlib` genérico
  (`module_path.rpartition(".")` + import) — **não precisa morar dentro de
  `problems/<nome>/`**. Duas ou mais pastas de problema podem apontar `rules_class` pra uma
  classe `Rules` só, vivendo em um terceiro lugar (ex.: `problems/_shared/rules.py`).
- **`ProblemData.config_dir`** é só uma `str` — o contrato Python (`core/problem_data.py`) só
  exige esse campo. Nada impede dois `load_data()` diferentes apontarem pro mesmo diretório de
  YAMLs, se o shape do dado (nomes de atributo, aridade de cada dict) for idêntico.

Consequência prática: se dois problemas têm **mesma matemática, dado diferente**, o único
arquivo que precisa divergir é `data_loader.py` — todo o resto (`config/*.yaml` inteiro +
`rules.py`) pode ser um único conjunto compartilhado.

**Quando os dois problemas divergem de fato** (uma constraint só faz sentido pra um deles):
- **Divergência fixa por instância** (ex.: "esse problema nunca usa essa constraint", sabido de
  antemão) → cada problema mantém sua própria cópia pequena de `model_constraints.yaml`/
  `model_objective.yaml` (`enabled`/`default` diferentes), continuando a apontar `rules_class`
  pro mesmo `rules.py` compartilhado. É divergência de **config**, não de lógica.
- **Divergência que depende do dado carregado em runtime** (ex.: "liga/desliga conforme um
  valor que só se sabe depois de ler os dados") → YAML shared genuíno, e quem decide é código:
  `Constraints.set_enabled(model, {"nome": bool, ...})` / `Objective.set_active(model, "nome")`,
  chamados explicitamente depois de `Model.build()` — os métodos ad-hoc documentados em
  "Attaching vs. enabling" (`docs/configuration.md`), pensados exatamente pra decisão que
  depende de `data` não virar `enabled` estático no YAML. É o mesmo mecanismo que
  `ScenarioRunner` usa entre builds de cenário (`active_constraints`/`active_objective` direto
  pros métodos ad-hoc, sem rebuild).

**Granularidade mista de dado dentro do mesmo `ProblemData`:** cada Parameter/Variable declara
seu próprio `index:`, independente dos outros — não existe granularidade única imposta.
`demanda` pode ser `index: [PRODUTO, MES]` (dict chaveado por tupla) enquanto `receita` é só
`index: [PRODUTO]` (fixo, sem mês) — uma regra indexada por `[PRODUTO, MES]` pode misturar os
dois na mesma fórmula sem problema. `data_loader.py` pode combinar quantas fontes brutas quiser
(dataframes/tabelas/CSVs, cada uma na sua granularidade natural, sem desnormalizar pra caber
numa tabela só) — o único requisito é que o resultado final bata os nomes de atributo e a
aridade que os YAMLs referenciam via `source: data.<atributo>`.

## Extension points

- **`strategy/registry.py`**: `MilpStrategy` está registrada sob `optimization_type="milp"`,
  `"lp"` **e** `"nlp"` — o mesmo `build_model`→`solve`→`extract_solution` serve os três, porque
  nada na classe assume linearidade. Trocar de linear pra não-linear é só mudar `solver_name`
  no `model_solver.yaml` do problema (ex.: `ipopt`/`cyipopt`). CP/metaheurística ainda não têm
  strategy própria — é o próximo ponto de extensão natural, não assumir que já existe sem
  confirmar no registry.
- **`solver/infeasibility/registry.py`**: escolhe o diagnóstico automaticamente pelo
  `solver_name` do profile ativo — IIS nativo (Gurobi/CPLEX, via `pyomo.contrib.iis`) vs
  relaxação elástica / método de Chinneck (HiGHS, SCIP, outros — SCIP ainda sem IIS nativo
  exposto em Python).

## Comportamento em solve-time

- **Infeasible**: `result.values` vem `{}`; sempre checar `result.is_infeasible` antes de
  indexar. Diagnóstico automático vai pra `result.infeasibility` (`infeasibility.enabled`, on
  por default). `suspected_bound_conflict=True` sinaliza que o problema provavelmente está em
  um bound/domain/`fix()`, não numa constraint geral (relaxação elástica só toca constraints).
- **Sensitivity** (`sensitivity.enabled`, off por default — custa um resolve extra): fixa
  binárias/inteiras (trocando o domínio pra contínuo antes de fixar) e resolve de novo com
  Suffixes de dual/reduced cost. Em problemas 100% binários (knapsack, assignment) os duais
  tendem a vir zero — esperado, não bug. `rc` pode vir `None` dependendo do solver (sempre
  `None` em `appsi_highs`).
- **Warm start** (`warm_start: true` em `model_scenarios.yaml`) só funciona com interfaces
  `appsi_*` (HiGHS/Gurobi/CPLEX); `ipopt`/`cyipopt` rejeitam a kwarg `warmstart` inteira (não é
  opcional pra eles, é rejeição total da chamada). `solve_compat.py`
  (`solve_dropping_unsupported_kwargs`) descobre e cacheia por `solver_name` quais kwargs cada
  interface aceita, tentando e removendo em loop até sobrar só o que o solver aceita — sem
  lista hardcoded por solver.

## Scaffold e bootstrap de projeto

- `optframework-new <nome>` (instalado junto da dependência) gera `problems/<nome>/` completo
  (`config/` com os 5 YAMLs obrigatórios + `data_loader.py` + `rules.py` + `run.py`) já rodável
  (placeholder `minimize sum(x)`), sem copiar nenhum arquivo do framework.
- `uvx copier copy --trust gh:VictorNMou/opt-base-framework --vcs-ref vX.Y.Z my-project`
  bootstrapa um projeto novo inteiro numa tacada (`uv init` + `uv add` + `optframework-new`
  internamente) — `--trust` é necessário porque o template roda `_tasks` reais.

## Perguntas que provavelmente exigem ler a fonte, não só este resumo

- Schema exato de um campo de YAML não coberto acima (ex.: sintaxe completa de `bounds`/
  `within`) → `docs/configuration.md` no repo do framework.
- Comportamento de uma versão específica instalada num repo consumidor → ler o `.py` no
  `site-packages` (ver "Onde achar a fonte" acima), não assumir que o resumo acima já reflete
  a versão pinada.
- Qualquer coisa envolvendo Databricks/Spark/plataforma externa → o core nunca importa SDK de
  plataforma (`docs/architecture.md`, seção "Integrating with external platforms") — se a
  pergunta pressupõe integração direta, é sinal de que a camada certa é o "workflow layer" do
  projeto consumidor, não o framework.
