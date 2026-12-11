---
name: natura-forecast-categorias
displayName: Forecast de Categorias Natura — roteiro por categoria
description: Roteiro para levar uma categoria de planejamento da Natura (venda direta, ciclos) do modelo v2 ao fechamento no forecast_categorias_plan — diagnóstico, rodadas em ordem, leitura do compara_rodadas, regra de decisão e registro.
version: v1.0
author: Victor (forecast de categorias de planejamento)
source: INTERNAL
tags:
  - forecast
  - lightgbm
  - tweedie
  - venda-direta
  - ciclos
  - categorias-de-planejamento
categories:
  - ML_OTIMIZACAO
domains:
  - VENDA_DIRETA
  - PIN
runsScripts: false
---

# Forecast de Categorias Natura — roteiro por categoria

## Objetivo

Guiar o trabalho de melhoria de **uma categoria de planejamento por vez** no repositório
`forecast_categorias_plan` (Igarapé/PIN, LightGBM Tweedie, horizonte 5, `eval_lag` [4, 5]),
do modelo `cat_<slug>_v2` até a categoria "fechada": configuração final adotada, registrada e
à frente dos baselines.

Use ao ouvir pedidos como "vamos começar SABONETE", "próxima categoria", "próxima rodada",
"rodei o 03, compara", "fechar a categoria", ou ao planejar uma mudança de feature, alvo,
Tweedie ou pós-processamento em uma personalidade `cat_*`.

Esta skill **não repete** o que outras cobrem:
- framework Igarapé (notebooks, Runners, catálogo, DQ) → skill `ml-forecast-igarape`;
- método genérico de forecast segmentado com LightGBM (viés persistente × ruído, alvo
  relativo, Tweedie, HPO) → skill `demand-forecasting-lightgbm`.

Referências desta skill (abrir sob demanda):
- `references/dominio-natura.md` — ciclos, ocasiões, desconto, consultoras ativas e base de
  venda: os fatos de negócio que geram as hipóteses.
- `references/caso-perfumaria.md` — a primeira categoria fechada, rodada a rodada, com o que
  passou, o que não passou e por quê.
- `references/leitura-de-resultados.md` — como ler o `compara_rodadas`, os três baselines e
  o fator de viés.

## Regras de trabalho (valem em toda categoria)

1. **Uma mudança por rodada.** Juntar mudanças só se o Victor pedir, e registrar que o ganho
   não é atribuível a cada uma.
2. **2025 decide, 2026 confirma.** Janelas: diagnóstico 2024 (sobrepõe o HPO, otimista),
   validação 2025, teste 2026. Uma rodada que melhora 2026 e piora 2025 **não passa**.
3. **Referência explícita.** Toda rodada é comparada contra uma run nomeada (prefixo de 8
   caracteres do `run_id`), escolhida no widget `referencias` do `compara_rodadas`. Rodada
   revertida não vira referência.
4. **Uma personalidade por categoria, alterada no lugar.** Sem variantes `_v3`, `_v4`; o
   histórico fica no MLflow (`final_run_config.yml` de cada run).
5. **O desconto precisa continuar relevante.** O modelo existe para simular desconto no app.
   Nunca tirar o desconto nem esvaziá-lo como solução; tornar o efeito confiável
   (reformular a feature, restrição monotônica) e medir pela **curva de resposta**, não só
   pela importância.
6. **Toda feature precisa existir na hora da simulação no app.** Antes de propor, dizer de
   onde o app tira o valor no ciclo simulado (plano comercial, calendário estratégico, plano
   de ativas). Valor realizado do ciclo é vazamento.
7. **Ocasiões só pelo calendário estratégico.** Nada de regra por número de ciclo nem
   correção manual da tabela.
8. **O Claude não executa.** Não roda notebooks, jobs, consultas, Databricks Connect nem
   deploy; escreve e analisa código. O Victor roda e traz o resultado (normalmente as saídas
   salvas do `explore/compara_rodadas.ipynb`, que o Claude pode ler).
9. **Plan mode** para cada rodada não trivial; registrar cada rodada em `DECISIONS.md` no
   formato Decisão / Razão / Alternativas descartadas / Resultado / Atualização.
10. **Foco na categoria corrente.** Não generalizar mudanças para as outras categorias nem
    para a `global_v2` (congelada).

## Passo 0 — Abrir a categoria

1. Ler `CLAUDE.md`, `DECISIONS.md` (entradas da categoria anterior e "X fechada") e
   `docs/10_estado_atual_e_pendencias.md`. A ordem das categorias é por volume:
   PERFUMARIA, SABONETE, PRESENTES, CORPO, DESODORANTE, CABELO, MAQUIAGEM, INFANTIL,
   AMOSTRA, CRER PARA VER, ROSTO, ÓLEO, PROTEÇÃO SOLAR, BARBA.
2. **Analisar a série e conversar antes de propor plano.** Pedir ao Victor que rode os
   notebooks de diagnóstico com o widget `categoria` na categoria nova (Passo 1).
3. Quando o Victor aprovar começar as rodadas, a personalidade perde o sufixo:
   `cat_<slug>_v2` → `cat_<slug>` em `config/exp/data_config_exp.yml`,
   `model_config_exp.yml`, `validation_config_exp.yml` e `dq_tests/train_data_quality.yml`,
   com bloco próprio de modelo e de validação (como `cat_perfumaria`: `cutoff_ds` 157,
   `n_windows` 51). Atenção: `cat_crer_para_ver` contém `_ver` e casa com a entrada
   versionada do `catalog_exp.yml`; precisa de entrada própria.
4. Rodada 0: rodar o `03` com a config renomeada e sem outra mudança, para ter a referência
   da categoria nas linhas atuais.

## Passo 1 — Diagnóstico (antes de qualquer rodada)

| Notebook | Seção | O que procurar | Hipótese que pode sair |
|---|---|---|---|
| `explore/distribuicao_target.ipynb` | 3–5 | assimetria, CV, mudança de nível 2024+ contra antes | janela de treino, alvo por consultora |
| | 6 | nível da categoria nos ciclos de ocasião (cai como PERFUMARIA ou sobe como PRESENTES?) | `lag_sazonal_ocasiao`, flags |
| | 7 | correlação desconto × quantidade **separada** com/sem ocasião; regimes de desconto | delta de desconto contra o par sazonal, restrição monotônica |
| `explore/ativas_consultoras.ipynb` | 7 | baseline sazonal em volume, × ativas realizadas, × ativas planejadas | alvo por consultora (se × realizado ganha bem do volume; decidir sempre pelo × realizado, a régua do backtest, e não pelo × planejado, que só mede o custo do plano de ativas) |
| `explore/compara_rodadas.ipynb` | 5 | viés da v2 por ano: estável ou trocando de sinal? | correção de viés só no fim e só se estável |

Fatos de negócio por trás de cada hipótese: `references/dominio-natura.md`.

## Passo 2 — Rodadas candidatas, em ordem

Cada linha é uma **hipótese a confirmar na categoria**, não uma configuração a copiar. A
ordem vem de PERFUMARIA (`references/caso-perfumaria.md`): primeiro features e alvo,
depois a perda, por último o pós-processamento — calibrar p e fator antes de fechar
features e alvo é retrabalho.

| # | Rodada | Mudança | Olhar | Passa se |
|---|---|---|---|---|
| 1 | Janela e enxugamento | `inicio_cd_ciclo: 201901` (calendário estratégico só existe de 2019); cerca de 11 features (tirar lags isolados, `media_movel_3`, `nr_ciclo`, `sin_k2`/`cos_k2`, contagens por família) | WMAPE por ano | 2025 melhora |
| 2 | Sazonalidade por ocasião | `lag_sazonal_ocasiao` no lugar de `lag_sazonal` (que vai para `context_cols`, o baseline precisa dela); `min_child_samples` 1–5 | 2024 (calendário adiantado), `num_leaves` | 2025 melhora |
| 3 | Desconto | `delta_desconto_sazonal` (desconto − desconto do par por ocasião) no lugar de `desconto_medio_promo` (que vai para `context_cols`); `monotone_constraints: {delta_desconto_sazonal: 1}` por nome | curva de resposta (sem degrau, crescente), viés de 2026 | 2025 não piora e a curva fica crescente e plausível |
| 4 | Plano comercial | manter `n_skus_nao_promo` como entrada do plano (tirá-la em PERFUMARIA subiu as previsões em 5–9 pp e piorou 2026) | nível das previsões | — (decisão de negócio) |
| 5 | Alvo por consultora | `target_column: y_por_cn`, `escala_alvo: ativas` (em `context_cols`), features do alvo `_por_cn` | viés vira estável? baseline × realizado | 2025 melhora contra a referência |
| 6 | Tweedie p | grade fixa 1,2 / 1,4 / 1,8, uma run do `03` por valor (HPO refeito) | WMAPE de 2025 | menor WMAPE de 2025 |
| 7 | Correção de viés | `modeling.correcao_vies.janela_ciclos: 19` | viés 2025–26 perto de 0, fator ~ 1/(1+viés) | 2025 melhora (2024 fica igual por construção) |

Testados em PERFUMARIA e **não** adotados (não repetir sem motivo novo):
- peso de recência (`modeling.peso_recencia`, meia-vida 2 e 3 anos): troca −2 pp em 2026
  por +2 pp em 2025 — em aberto;
- alvo relativo ao par sazonal (`y / lag_sazonal_ocasiao`): multiplica o efeito do delta de
  desconto e explode 2026 (+48% de viés) — descartado;
- estimar o p pela distribuição: inválido numa série única com ocasiões — usar a grade.

## Passo 3 — Ler o resultado

Detalhe em `references/leitura-de-resultados.md`. Em resumo, nesta ordem:
1. As linhas por janela batem com as da referência? Se o `01` rodou com um ciclo novo, a
   comparação não é nas mesmas linhas — anotar a ressalva.
2. WMAPE (b) e viés **por janela e ano**, e o Δ contra a referência.
3. Por lag (4 e 5): a melhora precisa aparecer nos dois.
4. Baseline justo: com alvo por consultora, comparar com o baseline sazonal por consultora ×
   ativas realizadas (seção 7 do `ativas_consultoras`), não só com o de volume.
5. Viés estável entre os anos ou trocando de sinal.
6. Curva de desconto (seção 7 do `compara_rodadas`) e importância (seção 6).
7. Hiperparâmetros do campeão: idênticos à referência significam que a diferença é só a
   mudança testada.

Veredito: aplicar a regra 2 (2025 decide, 2026 confirma) e **deixar a decisão com o
Victor**. Registrar o resultado na entrada da rodada em `DECISIONS.md` e na memória.

## Passo 4 — Fechar a categoria

Fecha-se quando as rodadas da ordem foram feitas e o modelo ganha dos baselines em 2025 e
2026, ou quando o Victor decidir.

- [ ] `DECISIONS.md`: entrada "[data] <CATEGORIA> fechada" com config final, números
      finais contra a v2 e os baselines, pendências e próxima categoria.
- [ ] `docs/10_estado_atual_e_pendencias.md`: linha "Rodada de melhoria" e parágrafo das
      próximas frentes.
- [ ] `CLAUDE.md` do projeto: estado do trabalho.
- [ ] Memória do projeto: resultado final e próxima categoria.
- [ ] Notebooks de `explore/`: remover seções que só serviram à categoria e ficaram
      inconclusivas.
- [ ] Aba da categoria acrescentada à página única (Artifact) pela skill
      `natura-forecast-relatorio-categoria`, com o link no `DECISIONS.md`.
- [ ] `git diff` revisado, ruff em `src`, temporários removidos, mensagem de commit
      sugerida (sem commitar).
- [ ] Pendências do app anotadas (o `05` multiplica a previsão por consultora pelas ativas
      planejadas e pelo `fator_vies.json` da run).

## Verificação de cada rodada

- [ ] A mudança é uma só e está descrita na `description` do `model_config_exp.yml`.
- [ ] Toda feature nova existe no app no ciclo simulado.
- [ ] Nada usa valor realizado do ciclo previsto (exceto as ativas realizadas no backtest,
      que é a convenção do D-30 e fica registrada como ressalva).
- [ ] Teste local leve (pandas, sem Spark) das funções novas; o resto o Victor roda.
- [ ] O Victor sabe o que rodar (`02` só se mudou feature; senão só o `03`) e qual run
      marcar como referência.

## Armadilhas conhecidas

- **Ciclo novo na base** muda as linhas das janelas (ex.: 38/38/25 → 37/38/27) e a
  comparação deixa de ser exata.
- **Runs idênticas**: seeds fixas reproduzem a run; duas runs iguais são esperadas quando a
  config não mudou (bom teste de reprodutibilidade).
- **Referência errada**: o padrão antigo "duas últimas runs" pegava rodadas revertidas; usar
  o widget `referencias`.
- **2024 otimista**: a janela de diagnóstico se sobrepõe ao HPO (`cutoff_ds` 157).
- **Importância por ganho engana**: o desconto pode ter 20% do ganho por servir de pista das
  ocasiões; a curva de resposta é a régua.
- **Restrição monotônica +1 não bloqueia confusão positiva** (ciclos com mais desconto e
  mais volume por outro motivo).
- **Delta de desconto fora do suporte** (2026 com +10 a +20 pp): a árvore trata como o
  maior delta visto; acompanhar o viés de 2026.
- **Ativas planejadas sem histórico na origem**: a tabela é recriada e só guarda 7 dias; o
  backtest usa as realizadas e as métricas não incluem o erro do plano.
- **Descartar o alvo por consultora pelas ativas planejadas** (SABONETE, 2026-10-16): régua mais dura
  que a usada em PERFUMARIA; o critério é o baseline × realizado, com a ressalva do plano anotada.
- **Correção de viés com viés instável** piora o ano seguinte; aplicar só depois de o alvo
  por consultora estabilizar o viés.
