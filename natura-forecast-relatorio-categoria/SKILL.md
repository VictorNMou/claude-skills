---
name: natura-forecast-relatorio-categoria
displayName: Forecast de Categorias Natura — relatório da categoria
description: Gera e publica as páginas (Artifact) das categorias de planejamento fechadas no forecast_categorias_plan, uma por base (antiga e transvd) — visão geral com os campeões e a metodologia, e uma aba por categoria com a métrica final contra os baselines, previsão × real no backtest, features e, quando houver, resposta ao desconto — a partir dos JSON exportados pelo compara_rodadas.
version: v1.3
author: Victor (forecast de categorias de planejamento)
source: INTERNAL
tags:
  - forecast
  - relatorio
  - artifact
  - venda-direta
  - desconto
categories:
  - ANALISE_BI
  - ML_OTIMIZACAO
domains:
  - VENDA_DIRETA
  - PIN
runsScripts: true
---

# Forecast de Categorias Natura — relatório da categoria

## Objetivo

Manter uma página por base de venda, no mesmo template:

| Base | Página | JSON de página | JSON das categorias |
|---|---|---|---|
| Antiga (`skus_faturados_br`) | "Forecast por categoria" (https://claude.ai/artifact/XsRtRqZP8AU7M37vjyXTpk), histórico | `assets/pagina_base_antiga.json` | `explore/relatorios/cat_<slug>.json` |
| transvd (`vp_*` do D-30 SKU) | "Forecast por categoria · base transvd" (__LINK_TRANSVD__) | `assets/pagina_transvd.json` | `explore/relatorios/transvd/cat_<slug>.json` |

Cada página tem uma aba de visão geral (tabela-resumo com o campeão de cada categoria e a metodologia de
treino e avaliação) e uma aba por categoria fechada (`cat_<slug>`) que mostra:
1. a **métrica final**: as métricas do campeão em todas as janelas (WAPE, WAPE Natura, viés,
   MAE e RMSE, o recorte das `champ_*` do `03`) e WAPE, WAPE Natura e viés em 2024 / 2025 /
   2026 (lags 4 e 5), contra os dois baselines da base (antiga:
   baseline sazonal em volume e baseline sazonal por consultora × ativas realizadas; transvd:
   referência do plano e referência × ativas realizadas);
2. a **previsão × real** ciclo a ciclo no backtest, com as ocasiões e o fator de viés;
3. as **features** do modelo final, com família, descrição e participação no ganho;
4. a **resposta ao desconto** (volume relativo de 5% a 50%) por grupo de ciclos, quando a run tem
   `curva_desconto.json` (a seção fica oculta sem curva; o modelo da base transvd não gera curva).

Use quando o Victor pedir "o relatório / a página / o artefato da categoria", ao fechar uma
categoria (Passo 4 da skill `natura-forecast-categorias`, que acrescenta a aba dela) ou para
atualizar a página depois de uma rodada nova.

## Pré-condições

- A categoria tem uma run do `03` adotada como final, com `feature_importance.json` (e
  `curva_desconto.json`, quando o modelo usa `desconto_medio_promo` ou `delta_desconto_sazonal`).
- O Claude **não acessa o Databricks**: o Victor roda o notebook; o Claude lê o JSON local,
  escreve os textos, gera e publica a página.

## Arquivos desta skill

| Arquivo | Papel |
|---|---|
| `assets/exporta_relatorio.py` | Código da seção 10 ("Relatório da categoria") do `explore/compara_rodadas.ipynb`; grava `explore/relatorios/transvd/<personalidade>.json` (`PASTA_RELATORIOS`), com os baselines de `BASELINES_RELATORIO` |
| `assets/relatorio.template.html` | Template das páginas (HTML + CSS + JS inline, abas por hash `#<personalidade>`, gráficos em SVG, temas claro e escuro) com os marcadores `__TITULO__`, `__PAGINA__` e `__DADOS__`; a tabela de janelas sai dos dados |
| `assets/pagina_base_antiga.json`, `assets/pagina_transvd.json` | O que é da página: título, rótulo do topo, textos da visão geral e da metodologia (lista de `[título, texto]`) e nomes dos dois baselines (`nome` e `curto`) |
| `scripts/gera_pagina.py` | Valida cada JSON e o JSON de página (`--pagina`, padrão o da base antiga), recusa personalidade repetida, completa as métricas a partir da série (WAPE Natura por ano e lag e `metricas.todas`, conferindo WAPE e viés por ano contra o JSON) e injeta tudo no template |

## Passos

1. **Conferir a seção 10.** `explore/` não é versionado: se o `compara_rodadas.ipynb` não
   tiver a seção "## 10. Relatório da categoria", inserir uma célula markdown e uma de código
   com o conteúdo de `assets/exporta_relatorio.py` antes da última célula, e incluir
   `import json` na célula de imports. Conferir com o lint F do ruff no notebook.
   Ajustar à base: `BASELINES_RELATORIO` (expressões Spark SQL sobre o `MODEL_INPUT`;
   transvd `{'baseline': 'ref_plano', 'baseline_cn': 'ref_plano_ativas'}`, base antiga
   `{'baseline': 'lag_sazonal', 'baseline_cn': 'lag_sazonal_por_cn * ativas'}`) e
   `PASTA_RELATORIOS` (`relatorios/transvd` ou `relatorios`), para não sobrescrever o JSON da
   outra base. A seção reaproveita `selecionadas`, `RUNS_IMPORTANCIA`, `empilhado`,
   `carrega_tabela`, `curvas`, `resposta`, `desconto_real`, `limites`, `crescentes`,
   `por_grupo` e `tabela_model_input` das seções anteriores.
2. **O Victor roda** o `compara_rodadas` com só a personalidade da categoria no widget
   `personalidades` e a run final em `RODADA_RELATORIO` (rótulo da rodada ou prefixo do
   `run_id`, que precisa estar entre as rodadas carregadas). A seção 10 mostra a
   tabela-resumo e grava o JSON. A série traz todas as origens do backtest nos lags 4 e 5:
   as anteriores ao diagnóstico ficam na janela `anterior`, fora das métricas por ano, e
   entram em "todas as janelas", que assim reproduz as `champ_*` do `03` (na base transvd,
   `n_windows: max` começa o backtest antes de 2024).
3. **Conferir o JSON** contra o `compara_rodadas` (seção 5) e o `DECISIONS.md`: WAPE e viés
   por ano iguais; o baseline × ativas realizadas perto do da seção 7 do `ativas_consultoras`.
4. **Escrever os textos** em `dados['textos']`, a partir da entrada "<CATEGORIA> fechada" e
   das rodadas da categoria no `DECISIONS.md`. Linguagem para quem planeja, sem jargão de
   código, frases curtas, em português:
   - `resumo` (1–2 frases): o que o modelo prevê e o resultado em uma linha;
   - `metricas`: como ler os três anos e o que os baselines significam;
   - `serie`: o que se vê na curva (ocasiões, viés, ano com calendário diferente);
   - `features`: o que o modelo usa e por que o desconto aparece como delta;
   - `desconto`: como ler a curva, o suporte e o limite da extrapolação;
   - `notas` (lista): ressalvas (ativas realizadas no backtest × planejadas no app,
     2024 sobreposto ao HPO, fator de viés de produção).
   Gravar o JSON com os textos (o arquivo fica em `explore/relatorios/`, fora do git).
5. **Gerar a página** da base com todas as categorias fechadas nela, na ordem de volume (é a
   ordem das abas e da tabela da visão geral), com o Python do projeto:
   - antiga: `python scripts/gera_pagina.py explore/relatorios/cat_perfumaria.json
     explore/relatorios/cat_presentes.json … --saida explore/relatorios/forecast_categorias.html`;
   - transvd: `python scripts/gera_pagina.py explore/relatorios/transvd/cat_perfumaria.json …
     --pagina assets/pagina_transvd.json --saida
     explore/relatorios/forecast_categorias_transvd.html`.
   A página fica em `explore/relatorios/` (fora do git) e é sobrescrita a cada geração: é
   sempre a cópia local da versão publicada. Avisos de texto faltando indicam que a aba usará
   o texto padrão.
6. **Conferir uma vez** (preview do Artifact quando houver; senão, `jsc` do macOS para a
   sintaxe do script) e **publicar** com o Artifact tool: `file_path` =
   HTML da base (caminho absoluto), `icon: "chart"` só na primeira vez. Sempre no mesmo link
   da base: passar `url` da tabela do Objetivo (ler antes com `action: "read"` em outra
   sessão). O título vem do `<title>` (o `titulo` do JSON de página). Uma aba por categoria,
   não um Artifact por categoria; uma página por base.
7. **Registrar** na entrada "<CATEGORIA> fechada" do `DECISIONS.md` que a aba foi publicada
   (link da página da base com `#cat_<slug>`) e atualizar a memória do projeto.

## Regras

- Volumes em unidades reais (milhões por ciclo), como nos notebooks.
- A página é privada ao publicar; não usar marca, logo nem identidade visual da Natura.
- Nenhum número é escrito à mão no HTML: tudo vem do JSON. Os textos citam só números que
  estão no JSON ou no `DECISIONS.md`.
- Mudança de layout ou de gráfico vai para o template desta skill (vale para todas as
  categorias e as duas páginas), não para o HTML gerado; texto de metodologia e nome de
  baseline vão para o JSON de página da base.

## Verificação

- [ ] `gera_pagina.py` termina sem erro (falha com a lista de chaves faltando).
- [ ] Métricas por ano da página = seção 5 do `compara_rodadas` da mesma run (WAPE, viés e
      WAPE Natura).
- [ ] Painel "todas as janelas" = tabela "Campeão no 03" do `compara_rodadas` (WAPE, WAPE
      Natura, viés, MAE e RMSE).
- [ ] Com o template alterado, a página antiga regenerada com `pagina_base_antiga.json` tem os
      mesmos dados injetados que a versão anterior.
- [ ] Tooltips da série e da curva batem com as tabelas de dados recolhíveis.
- [ ] Página legível em tema claro e escuro e na largura de celular.
- [ ] Link registrado no `DECISIONS.md` e na memória.

## Armadilhas

- `empilhado` não tem `cd_ciclo`, flags nem fator: a seção 10 relê o backtest bruto na
  versão Delta da rodada.
- Os baselines são lidos do `MODEL_INPUT` na versão lida pela run (`INPUT_VERSION_*`); usar
  outra versão mistura dados. Baseline nulo num ciclo do backtest interrompe a seção 10.
- A seção 10 grava em `PASTA_RELATORIOS`; trocar de base sem trocar a pasta sobrescreve o
  JSON da outra base, que fica fora do git.
- Na importância do `compara_rodadas`, `delta_desconto_sazonal` cai em "outras"; a seção 10
  usa a família "desconto".
- O sandbox bloqueia o Chrome headless; não tentar contornar.
