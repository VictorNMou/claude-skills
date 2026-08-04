---
name: modular-optimizer-new-problem
description: Checklist curto para começar um problema novo do zero dentro de um otimizador MILP/Pyomo já modularizado (framework já existe, sem código legado envolvido — ver skill irmã `modular-optimizer-convert-problem` para o caso de converter algo que já existe). Use quando o pedido é "criar um problema novo", "adicionar um caso X ao framework".
---

# Novo problema do zero (framework já existe)

Companion de `modular-optimizer-architecture` (constrói/refatora o framework) e
`modular-optimizer-convert-problem` (converte código legado). Esta é só o checklist mecânico de
"framework pronto, problema novo, sem legado".

## Como fazer

Copie a pasta de um problema de referência (`problems/<referência>/`) e adapte — não redesenhe
a estrutura do zero:

```
problems/<nome>/config/model_{sets,parameters,variables,constraints,objective}.yaml
problems/<nome>/data_loader.py   # dataclass (contrato ProblemData: precisa de config_dir) + load_data()
problems/<nome>/rules.py         # <Nome>Rules / <Nome>Objectives — um método por constraint/objective
problems/<nome>/run.py           # load_data -> Strategy.build_model -> solve -> checar is_infeasible -> extract_solution
```

O schema de cada YAML (o que `source`/`index`/`domain`/`enabled`/`default`/`sense` significam)
está documentado no README do projeto — não repita aqui, só siga o exemplo de referência.

## As duas coisas que mais gente erra

- **`rules.py` não herda de nenhuma classe-base** — só `__init__(self, data): self.data = data`
  em cada classe, se o orquestrador do framework instancia `rules_class` por duck typing (sem
  `isinstance`). Confira isso no orquestrador antes de criar uma base class "pra não repetir".
- **`run.py` tem que checar `result.is_infeasible` antes de indexar a solução** — o dicionário de
  valores vem vazio quando o solve dá infeasible; indexar direto é o erro mais fácil de copiar de
  um exemplo que só testa o caminho feliz.

## Verificação

Rode a suíte de testes do projeto, o lint, e o problema de fato (`run.py`) — não declare pronto
só porque os arquivos foram criados sem erro de sintaxe.
