---
name: modular-optimizer-convert-problem
description: Checklist curto para converter um otimizador MILP/Pyomo já existente (script solto, notebook) em um problema dentro de um framework já modularizado (o framework em si já existe — ver skill irmã `modular-optimizer-new-problem` para o caso de começar do zero, sem legado). Use quando o pedido é "portar/converter/migrar este otimizador para o framework".
---

# Convertendo um problema existente para o framework

Companion de `modular-optimizer-new-problem` (mesmo destino: `problems/<nome>/`, ver lá o
schema mecânico) e `modular-optimizer-architecture` (seção "Migrando de um legado: primeiro
diff, depois decida" — leia essa parte antes de tocar em qualquer lógica, o princípio de
"comparar byte a byte antes de assumir variante" vale aqui do mesmo jeito).

## O que essa conversão é, especificamente

Diferente de "problema novo do zero": aqui já existe um comportamento de referência (o script
legado) que a versão nova precisa igualar — a verificação não é só "roda sem erro", é "bate com
o legado".

Mapeamento direto legado → framework:

| No legado, normalmente é... | Vira, no framework |
|---|---|
| Listas/índices soltos no código | `model_sets.yaml` (`source: data.<atributo>`) |
| Coeficientes/dados hardcoded ou lidos de arquivo | `data_loader.py` (dataclass) + `model_parameters.yaml` |
| Variáveis de decisão declaradas soltas | `model_variables.yaml` |
| Cada bloco de restrição no código | um método nomeado em `<Nome>Rules` (`model_constraints.yaml`) |
| Função objetivo (ou as várias, se houver "modo rápido"/"modo ótimo" com objetivos diferentes) | um método por candidato em `<Nome>Objectives`, `sense` declarado no YAML |
| `solve()`/`solve_fast()`/`solve_optimal()` duplicados | um único profile de solver em config, nunca métodos separados |

## Regra específica de conversão

Documente toda divergência deliberada do legado explicitamente (docstring/comentário) — não
deixe implícito que o comportamento é idêntico quando não é. Ex.: se o legado bloqueava o solve
inteiro quando uma lista de ids vinha vazia e a versão nova só deixa aquela constraint não
existir, isso é uma decisão, não um detalhe.

## Verificação (o que muda em relação a "problema novo")

Além de testes/lint/rodar o problema (ver `modular-optimizer-new-problem`): rode legado e versão
nova com a **mesma instância de dados** e compare a solução (valor do objetivo, variáveis
selecionadas) — não só "não deu erro". Se os solvers/tolerâncias forem diferentes, deixe isso
explícito no output em vez de assumir que bateria exato.
