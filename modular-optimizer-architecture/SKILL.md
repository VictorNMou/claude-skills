---
name: modular-optimizer-architecture
description: Playbook para decompor um otimizador MILP/Pyomo (ou similar) monolítico em módulos YAML-driven, testáveis e com responsabilidade única (Sets/Parameters/Variables/Constraints/Objective/Solver). Use ao construir do zero ou refatorar um pipeline de otimização em produção — especialmente relevante para os agentes operations-research e data-scientist quando o pedido é "organizar/refatorar/produtizar este modelo de otimização".
---

# Arquitetura modular para otimizadores (Pyomo/MILP)

Destilado de uma migração real: um otimizador de promoções em Pyomo (~2 arquivos monolíticos,
milhares de linhas, funções de 400+ linhas) decomposto em módulos pequenos e testáveis dentro de
`src/modeling/`. Os princípios abaixo generalizam para qualquer otimizador MILP/LP/CP em produção,
não só o caso de origem.

## Quando usar

- Pedido para "organizar", "refatorar" ou "produtizar" um script de otimização que hoje é um
  arquivo único gigante (construção do modelo, resolução e extração de resultado tudo misturado).
- Construção de um otimizador novo que já nasce com essa separação em mente.
- **Não** é o playbook certo para protótipos exploratórios/notebooks de uma via — lá a
  formulação rápida (ver o agente `operations-research` padrão) importa mais que modularidade.

## Princípio central: um artefato Pyomo por classe, YAML-driven

Cada tipo de componente do modelo (Sets, Parameters, Variables, Objective, Constraints, Solver)
vira sua própria classe, seguindo o mesmo contrato:

```python
class <Artefato>(YamlComponentBuilder):
    _CONFIG_FILENAME = "model_<artefato>.yaml"

    def __init__(self, ..., config_path: str | None = None) -> None:
        self._config = self._load_config(config_path)

    def attach_to_model(self, model: pyo.ConcreteModel, overwrite: bool = False) -> None:
        ...  # lê self._config, constrói o componente Pyomo, chama self._add_component
```

Um orquestrador (`Model`) monta tudo na ordem correta e correta apenas uma vez:
`sets → parameters → variables → constraints` (objective é anexado à parte, pois depende de
uma escolha em tempo de execução — ex.: qual função objetivo usar).

Esse contrato genérico (`attach_to_model` lendo config e chamando `_add_component`) vale
literalmente para Sets/Parameters/Variables/Solver. Constraints e Objective são o **único**
caso onde a matemática em si (não só a leitura de config) precisa ficar do lado do problema,
não do framework — ver a seção "Constraints e Objective: Rules nomeadas por problema" abaixo
para o padrão específico desses dois.

**Por que YAML e não constantes no código:** qualquer número "mágico" (Big-M, tolerância,
threshold) que apareça na matemática da constraint deveria estar em
`config/model_<artefato>.yaml`, não hardcoded. Isso vale tanto para o valor em si quanto para
qual perfil/variante usar (ex.: perfil de solver "optimal" vs. "faster_not_optimal") — nenhum
nome de solver ou combinação de opções deveria estar hardcoded no Python.

## Mixin compartilhado — elimine duplicação de infraestrutura, não de matemática

Se `_load_config`/`_require`/`_add_component` (carregar YAML, validar campo obrigatório,
anexar-ou-substituir componente no `ConcreteModel`) aparecem byte-a-byte iguais em várias
classes, extraia um mixin (`YamlComponentBuilder`). Mas **não** generalize a lógica de negócio
de cada artefato — Sets/Parameters/Variables continuam com sua própria `attach_to_model`,
cada um sabendo construir seu próprio tipo de componente Pyomo (Constraints/Objective também
têm `attach_to_model` própria, mas a matemática em si vive numa classe Rules do problema —
ver seção dedicada abaixo).

Exceções legítimas ao mixin: um artefato que não anexa nada ao modelo (ex.: `Solver`, que
resolve e devolve resultado) só reaproveita `_load_config`/`_require`, nunca chama
`_add_component` — está tudo bem ser uma exceção parcial explícita, não force um contrato
uniforme que não faz sentido pro caso.

**Objective com múltiplos candidatos, um ativo por vez:** Pyomo aceita vários componentes
`Objective` simultâneos no mesmo `ConcreteModel`, desde que só um esteja ativo no solve
(`.activate()`/`.deactivate()`, herdados de `ActiveComponent` — o mesmo vale para
`Constraint`). Em vez de um único componente de nome fixo ("obj") reconstruído a cada troca
de perfil, o design que funciona bem na prática é: **todo objective declarado em config é
anexado como seu próprio componente**, nomeado pela chave; trocar de "perfil ativo" é só
(des)ativar os já existentes, sem reconstruir a expressão. `default` no YAML resolve qual
fica ativo quando nenhum perfil é passado explicitamente.

## Constraints e Objective: Rules nomeadas por problema, criação no framework

Erro fácil de cometer (e do qual só se recupera depois, com um refactor): criar **uma classe
por constraint/objective**, cada uma com um `build(model, data)` que constrói **e anexa** o
componente Pyomo ela mesma (`model.add_component(...)` cru dentro do próprio método). Parece
razoável, mas mistura duas responsabilidades que deveriam ficar separadas — o problema decide
"como anexar", quando isso é sempre a mesma lógica (nomear, checar overwrite) que já vive no
mixin. O sintoma é notar que o código do problema está fazendo o trabalho do framework, e que
não há "regras nomeadas" de verdade — cada classe só tem um `build()` anônimo por dentro.

**O padrão correto:** cada problema define **uma** classe de regras por artefato (uma para
constraints, uma para objectives), com um **método nomeado por constraint/objective** — não
uma classe por constraint, não um dispatcher genérico tipo `build_rule(model, name)`. Cada
método recebe `model` e devolve só a **expressão matemática** (nunca um
`pyo.Constraint`/`pyo.Objective` pronto — quem constrói o componente é o framework):

```python
# problems/<problema>/rules.py
class PedidoRules:
    def __init__(self, data: ProblemData) -> None:
        self.data = data

    def limite_capacidade(self, model: pyo.ConcreteModel) -> bool:
        return sum(model.peso[i] * model.x[i] for i in model.ITEMS) <= model.capacidade_max
```

**Não crie uma classe-base (`ConstraintRules`/`ObjectiveRules`) só para herdar esse construtor
de uma linha.** A orquestração (`Constraints.attach_to_model`/`Objective.attach_to_model`) lê
`rules_class` da config e instancia via `rules_cls(data)` — **duck typing puro, sem nenhum
`isinstance` check**. Uma base class nesse ponto não impõe contrato nenhum (nada verifica que
a classe de fato herda dela) e só serve pra evitar repetir `def __init__(self, data): self.data
= data` em cada `rules.py` — repetir essas duas linhas por problema é mais barato do que manter
uma abstração que não protege nada. (Achado numa revisão real: essa base class existiu por um
tempo no framework de origem e foi removida depois de confirmar, com grep, que nada no
orquestrador jamais checava o tipo.)

A orquestração (`Constraints.attach_to_model`) lê `rules_class` da config (uma vez, nível do
problema), instancia, e para cada família habilitada passa **o método bound diretamente como
`rule=`** — sem wrapper, sem função aninhada:

```python
rule_fn = getattr(rules, name)  # bound method, já com self implícito
self._add_component(model, name, pyo.Constraint(rule=rule_fn), overwrite=overwrite)
```

Isso funciona porque Pyomo chama `rule(model)` internamente, e um bound method já tem essa
assinatura exata — testado e confirmado que `pyo.Constraint(rule=...)` e
`pyo.Objective(rule=..., sense=...)` aceitam bound methods sem nenhum wrapper. Vantagens sobre
"classe que se autoanexa": (1) separação real — o problema só sabe matemática, o framework só
sabe anexar; (2) debugável de verdade — se a expressão falhar ao construir, o traceback aponta
pro método nomeado (`PedidoRules.limite_capacidade`), não uma linha anônima dentro de um
`add_component` genérico; (3) a config já descreve tudo: a **chave** em `constraints:`/
`objectives:` é ao mesmo tempo o nome do método e o nome do componente Pyomo final — uma
identidade só, sem redundância entre "nome da constraint" e "onde está a regra".

Quando uma família de constraints precisa de pré-processamento pesado de dados (joins,
filtros, cálculo de janelas) antes de virar expressão, adicione uma camada extra **opcional**,
sem forçar todo problema a usá-la:

1. **Preprocessor** (`ConstraintsPreprocessor`) — só manipulação de `pd.DataFrame`, sem Pyomo.
   Recebe tabelas cruas, devolve estruturas prontas (listas de ids, agrupamentos, etc.).
   **Mora no framework como classe-base, mas qualquer instância dela é do problema** — o
   framework nunca importa/instancia/chama `ConstraintsPreprocessor` diretamente; é uma
   ferramenta que o `__init__` de uma `XyzRules` de um problema específico pode compor por
   conta própria (`self.preprocessed = ConstraintsPreprocessor(...).preprocess()`), só quando
   a matemática de fato precisar disso.
2. **Rules** (a classe de regras do problema) — os métodos nomeados acima, agora podendo ler
   `self.preprocessed` em vez de dados crus.
3. **Orquestração** (`Constraints`) — sem mudança: mesma mecânica de `rule=` + `_add_component`.

Isso é o análogo, em código, de separar "ETL" de "modelo matemático" de "pipeline" — cada
camada pode ser testada/entendida isoladamente.

## Fronteira workflow vs. modeling

Se o projeto tem uma camada de "workflow" (notebook/job que lê tabelas de um data warehouse,
Spark, etc.) e uma camada de "modeling" (o otimizador em si): leitura de tabela/fonte externa só
acontece no workflow. `modeling/` só recebe `pd.DataFrame`/estruturas Python já prontas como
parâmetro — no máximo lê arquivos de config locais (YAML). Isso mantém o núcleo de otimização
testável sem precisar de infraestrutura externa (Spark, banco, etc.) rodando.

Pela mesma razão, recálculo de métricas de negócio pós-solve (ex.: reconciliar
receita/margem a partir de volume/preço) e a gravação do resultado final em uma tabela também
ficam no workflow, não dentro de `get_results()`/equivalente do modeling — o modeling devolve o
resultado bruto da otimização (ex.: cenários selecionados), o workflow decide o que fazer com
ele depois.

## Migrando de um legado: primeiro diff, depois decida

Antes de assumir que dois métodos/blocos do legado são "variantes" que precisam de lógica
diferente, **compare byte a byte**. É comum achar que duas funções quase idênticas (ex.: "solve
rápido" vs. "solve ótimo") só diferem nos parâmetros passados pelo *call site* (ex.: qual seção
de config é lida), não na lógica em si — nesse caso, uma função parametrizada por um "perfil"
declarado em config substitui as duas, sem duplicar código.

Ao portar comportamento, **documente divergências deliberadas do legado explicitamente** (em
docstring/comentário, não escondidas). Exemplos reais desta migração:
- O legado pré-checava uma lista de constraints "falhas" e nem chamava o solver se alguma
  estivesse vazia — a versão nova deixa uma família de constraint degenerada (`id_list` vazia)
  simplesmente não gerar aquela entrada, sem bloquear o solve inteiro. É uma melhoria
  deliberada, mas muda comportamento — registrar isso, não deixar implícito.
- Uma checagem de status frágil no legado (`Solver.status == "ok"`, que não distingue
  "bateu time limit sem achar solução viável" de fato ótimo) não deveria virar o novo contrato
  só por inércia — prefira devolver o resultado bruto do solver (com
  `termination_condition`/`status`) e deixar quem chama decidir, em vez de embutir uma
  interpretação frágil dentro do wrapper genérico de "resolver".

## Solver: um método, parametrizado por perfil

`Solver.solve(model, profile="optimal")` lendo `config/model_solver.yaml` (perfis com
`solver_name`, `tee`, `options`, opcionalmente `description`) é preferível a duplicar
`solve`/`solve_faster`/`solve_optimal` como métodos separados. O `Solver` não interpreta
`termination_condition`/status — só resolve e devolve o objeto de resultado cru; diagnóstico de
inviabilidade é responsabilidade de uma camada separada (feasibility report, IIS, sweep de
constraints), não do wrapper de solve.

Sempre habilite `symbolic_solver_labels=True` no `opt.solve(...)` (argumento genérico do Pyomo,
funciona com qualquer solver — LP-writer como Gurobi/CPLEX, NL-writer/ASL como CBC/GLPK/Ipopt,
não é uma opção específica de um solver). Sem isso, variáveis/constraints chegam ao solver com
nomes genéricos (`x1`, `c3`) em vez de nomes legíveis (`selection[123]`) — o valor da solução
sempre volta certo de qualquer forma (o Pyomo mantém um symbol map interno), mas qualquer log
(`tee=True`) ou diagnóstico de inviabilidade futuro (IIS, arquivo `.lp`/`.ilp`) fica ilegível sem
isso. Custo de habilitar é essencialmente zero.

Guarde o resultado do solve (`self.results`) e faça o método de extração de resultado
(`get_results()`) falhar alto (`ValueError` claro) se for chamado antes de qualquer solve ter
rodado — principalmente se a variável de decisão tiver um `initialize` default (ex.: `0`), porque
nesse caso "nunca resolveu" e "resolveu e não selecionou nada" ficam indistinguíveis sem esse
guard, e isso é exatamente o tipo de falha silenciosa que devia ser evitada.

## Verificando sem o solver disponível

Solvers comerciais (Gurobi, CPLEX) frequentemente não estão instalados no ambiente do agente.
Isso não impede verificar a implementação:
- Lint (`ruff check` ou equivalente) em todos os arquivos tocados.
- `ast.parse(...)` para confirmar sintaxe válida.
- Import chain (`from pacote.modulo import Classe`) para confirmar que os imports resolvem —
  isso já pega erros de nome/caminho sem precisar rodar o solver.

Depois, escreva um checklist de verificação funcional explícito para o usuário rodar no
ambiente real (cluster/Databricks/CI com o solver instalado): rodar o pipeline ponta a ponta,
comparar contagem de linhas/seleção contra uma consulta direta ao modelo resolvido, testar
guards de erro (chamar extração antes de resolver deveria falhar, não devolver vazio), e
comparar tempo/gap entre perfis de solver quando relevante. Deixe claro para o usuário que a
verificação estática não substitui rodar de verdade.

## Anti-patterns a evitar

- Uma classe por constraint/objective com `build(model, data)` que constrói **e anexa** o
  componente Pyomo ela mesma (`model.add_component` cru dentro do método). Perde a proteção
  de overwrite centralizada, mistura "matemática" com "anexação", e não dá regras nomeadas de
  verdade — cada classe vira só um `build()` anônimo. Ver seção "Constraints e Objective"
  acima para o padrão correto (Rules com métodos nomeados + `rule=<método bound>`).
- Criar um "utilitário" cross-cutting antecipado (ex.: uma função genérica "aplica regra de
  negócio X") antes de dois artefatos realmente precisarem da mesma coisa — prefira alguma
  duplicação pequena a uma abstração errada cedo demais.
- Misturar leitura de fonte externa (Spark, banco) dentro de `modeling/` "só dessa vez, é mais
  rápido".
- Uma classe de artefato fazendo mais do que o nome promete (ex.: `Constraints` também
  recalculando métricas financeiras).
- Portar uma checagem de status frágil do legado só por ser o que já existia, sem reavaliar se
  faz sentido no contrato novo.
