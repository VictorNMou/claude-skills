# Caso PERFUMARIA: a primeira categoria fechada

PERFUMARIA (`cat_perfumaria`) é a categoria de maior volume e foi a primeira a ser levada da
v2 ao fechamento. Todas as rodadas abaixo usam WMAPE (b) nos lags 4 e 5, com os anos
2024 / 2025 / 2026 nas janelas diagnóstico / validação / teste. O viés é
`Σ(previsto − real) / Σ real`, positivo quando o modelo superestima. A fonte completa é o
`DECISIONS.md` do repositório.

## Rodadas

| # | Run | Mudança | WMAPE (b) | Viés | Decisão |
|---|---|---|---|---|---|
| 0 | v2 | `cat_perfumaria_v2`: 23 features, `lag_sazonal`, treino desde 201801 | 33,1 / 19,0 / 26,9% | — | ponto de partida |
| 1 | `92352c20`, `c7d2cd55` (idênticas) | treino desde 201901, 11 features, `lag_sazonal_ocasiao`, `min_child_samples` 1–5, restrição +1 no desconto bruto (quatro mudanças juntas, a pedido) | 23,5 / 15,9 / 21,1% | −12,5 / −7,9 / +9,0% | adotada |
| 2 | `9cd79736` | `delta_desconto_sazonal` no lugar do desconto bruto, com restrição +1 | 21,0 / 14,9 / 18,0% | −13,2 / −4,8 / +16,4% | adotada |
| 3 | `95418c8e` | sem `n_skus_nao_promo` | 20,5 / 14,8 / 23,5% | −3,7 / +0,6 / +23,5% | revertida: a contagem volta como entrada do plano |
| 4 | `93d2ef78` / `56271a3d` | peso de recência com meia-vida de 2 / 3 anos | 23,0 / 16,6 / 16,0% e 24,0 / 16,9 / 15,9% | +13,9% e +12,9% em 2026 | não passa (piora 2025); fica em aberto |
| 5 | `da7bbd0c` | alvo por consultora ativa (`y_por_cn`, `escala_alvo: ativas`) | 18,3 / 13,5 / 11,8% | −13,4 / −12,6 / −9,5% | adotada |
| 6 | `4b53a3d3`, `dd0c6877` | alvo relativo ao par sazonal (`y_por_cn / lag_sazonal_ocasiao_por_cn`) | 21,9 / 14,2 / 60,7% | −0,7 / −5,9 / +48,1% | descartada; o código saiu |
| 7 | `8458ba90` / `232e961b` / `a9d63464` | grade do Tweedie p = 1,4 / 1,8 / 1,2 | 18,3 / 13,5 / 11,8%; 17,7 / 15,1 / 11,6%; 17,2 / 13,1 / 11,8% | cerca de −12% em 2025 nos três | adotado p = 1,2 |
| 8 | `dc5886cb` | correção de viés por pós-processamento, janela de 19 ciclos | **17,2 / 9,5 / 9,4%** | **−12,3 / −0,4 / −0,4%** | adotada: configuração final |

Baselines:
- **Sazonal em volume:** 53,8 / 13,1 / 17,6%. Depois de um ciclo novo na base, 54,7 / 13,1 / 16,8%.
- **Sazonal por consultora × ativas realizadas:** 46,9 / 10,1 / 14,1%.
- **Sazonal por consultora × ativas planejadas:** 46,2 / 14,8 / 16,1%.

## Por que cada rodada passou ou não

1. **Rodada 1:** o `lag_sazonal` errava 2024 porque as ocasiões adiantaram um ciclo naquele
   ano, e o pareamento pela ocasião resolveu.
   - O HPO usou `min_child_samples` 5, sem folhas menores. A hipótese de que a árvore não
     conseguia separar as flags não se confirmou.
   - Na curva de resposta, o desconto bruto tinha um degrau: 10% de desconto dava 35% do
     volume. É a confusão com as ocasiões.
2. **Rodada 2:** o delta contra o par por ocasião tirou o degrau. Com 10% de desconto o
   volume foi a 82%, e a curva ficou plana acima de cerca de 25%.
   - O viés de 2026 subiu porque o delta de 2026 (+10 a +20 pp) fica quase fora do suporte
     do treino.
   - O Victor manteve o desconto, por refletir o esperado pelo negócio.
3. **Rodada 3:** a contagem de SKUs agia como sinal de nível (sortimento). Sem ela as
   previsões subiram de 5 a 9 pp, e o erro de 2026 piorou. A contagem volta como entrada do
   plano.
4. **Rodada 4:** qualquer peso de recência amplifica o último ano do treino.
   - Para prever 2025, esse ano é 2024, que foi atípico. Para prever 2026, é 2025, um ano
     normal.
   - O peso troca cerca de 2 pp entre os anos e não passa na regra, porque piora 2025.
5. **Rodada 5:** o viés deixou de trocar de sinal e ficou negativo e estável entre os anos.
   Foi essa estabilidade que tornou a correção de viés possível no fim.
6. **Rodada 6:** com o alvo relativo, o efeito do delta de desconto multiplica a defasagem.
   O delta alto de 2026 levou a curva a 133% com 30% de desconto e fez o viés explodir.
7. **Rodada 7:** a estimativa do p pela distribuição foi inconclusiva.
   - Por momentos em grupos ano × ocasião deu p̂ = −0,35: dentro de cada grupo a variância é
     diferença de nível, não ruído.
   - Pelo resíduo do backtest só havia 37 linhas.
   - A grade decidiu. Com p = 1,2 o modelo ficou menor (174 árvores e 20 folhas), e o viés
     ficou igual com qualquer p.
8. **Rodada 8:** o fator Σ real ÷ Σ previsto dos 19 ciclos já realizados em cada origem
   ficou em torno de 1,10 a 1,13.
   - Ele levou 2025 de 13,1% para 9,5% e 2026 de 11,8% para 9,4%, com melhora nos dois lags.
   - 2024 não muda, porque ali o fator é 1: o backtest ainda não tem os 19 ciclos anteriores.

## Configuração final

- **Dados:** treino desde 201901, alvo `y_por_cn` com `escala_alvo: ativas`. Ficam em
  `context_cols`: `cd_ciclo`, `ano`, `categoria`, `lag_sazonal`, `desconto_medio_promo` e
  `ativas`.
- **Features (11):** `lag_sazonal_ocasiao_por_cn`, `media_movel_6_por_cn`,
  `media_movel_12_por_cn`, `flag_maes`, `flag_namorados`, `flag_pais`, `flag_natal`,
  `sin_k1`, `cos_k1`, `delta_desconto_sazonal` e `n_skus_nao_promo`.
- **Modelo:**
  - LightGBM com objetivo Tweedie e p = 1,2;
  - `monotone_constraints: {delta_desconto_sazonal: 1}`;
  - HPO com 50 trials, `n_estimators` de 50 a 500, `learning_rate` de 0,01 a 0,1 em escala
    log, `num_leaves` de 4 a 31 e `min_child_samples` de 1 a 5.
- **Validação:** `cutoff_ds` 157 no HPO, 51 janelas de backtest com passo 1, `eval_lag`
  [4, 5].
- **Pós-processamento:** `modeling.correcao_vies.janela_ciclos: 19`; o `03` grava o
  `fator_vies.json`.
- **Importância final por ganho:**
  - `lag_sazonal_ocasiao_por_cn`: 65%;
  - `delta_desconto_sazonal`: 7%;
  - `sin_k1`/`cos_k1`: 11%;
  - médias móveis: 10%;
  - `n_skus_nao_promo`: 6%;
  - flags: 2%.

## Lições para as próximas categorias

- **A ordem importa.** Estabilizar o viés com o alvo por consultora vem antes de corrigir o
  nível com o fator. Com viés que troca de sinal, o fator piora o ano seguinte.
- **Mudanças grandes no nível** (sem a contagem de SKUs, com o alvo relativo) aparecem
  primeiro em 2026, o ano com o desconto fora do suporte.
- **Viés igual com qualquer p:** quando o viés não muda entre os valores do p, ele não vem
  da perda.
- **Um modelo menor** (p menor, menos árvores) generalizou melhor em 2025.
- **O desconto** costuma perder importância por ganho quando a confusão sai, e isso é
  esperado. A curva é que mostra se ele continua relevante.
