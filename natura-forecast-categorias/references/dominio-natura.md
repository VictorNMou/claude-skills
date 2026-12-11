# Domínio Natura: os fatos que geram as hipóteses

Fatos de negócio e de dados levantados no `forecast_categorias_plan` (venda direta Brasil,
categorias de planejamento). Os números de PERFUMARIA ilustram o padrão. Em cada categoria
nova eles precisam ser medidos de novo (Passo 1 da skill).

## Ciclos

- **O ciclo é a unidade de tempo**, e o ano tem de 19 a 21 ciclos: 19 em 2017–2019 e
  2024–2025, 20 em 2020, 2022 e 2023, e 21 em 2021.
- **A duração varia por época:** 38 dias em 2017–18, 29 em 2019–21, de 20 a 23 em 2022–23 e
  de 31 a 33 em 2025–26. Os dias do ciclo ficam fora das features.
- **`ds` é o rank sequencial do ciclo a partir de 201701:**
  - 201801 → 20;
  - 202320 → 138 (fim do HPO padrão);
  - ds 157 é o fim do HPO de PERFUMARIA;
  - ds 158 é o início de 2025;
  - 202613 → 189.
- **Ordem cronológica:** a frequência é "D" com `freq_int` 1, e `ds` só ordena os ciclos.
  Nunca usar o número do ciclo como data.
- **Calendário:** `platform.dw_o01dw_sisdmpm_replica.t_ciclo_operacional` com
  `cd_tipo_estrutura_comercial = 0`. Há ciclos sobrepostos (202118 e 202119 começam no mesmo
  dia).
- **Corte da base:** os 2 últimos ciclos da base ainda estão em faturamento e ficam fora.

## Ocasiões (Mães, Namorados, Pais, Natal)

- **Fonte única:** a tabela estratégica
  `product.otimizador_revista.ano_ciclo_tri_ciclos_estrategicos_salva_vidas`
  (`CICLOS_ESTRATEGICOS`), de 201901 a 202719.
  - É o plano conhecido antes do ciclo, então o app tem o valor.
  - Antes de 2019 não há calendário. Por isso as categorias trabalhadas treinam a partir de
    201901, sem copiar as flags de 2019 pelo número do ciclo.
- **Em 2024 as ocasiões adiantaram um ciclo:**
  - de 2019 a 2023: Mães nos ciclos 6–7, Namorados 8–9, Pais 11–12, Natal 16/17–20;
  - de 2024 a 2026: Mães 5–6, Namorados 7–8, Pais 10–11, Natal 16–19.

  O `lag_sazonal` (mesmo número de ciclo no ano anterior) passa a comparar ciclo de evento
  com ciclo sem evento. Em PERFUMARIA, o baseline sazonal deu 53,8% de WMAPE em 2024,
  contra 13,1% em 2025.
- **`lag_sazonal_ocasiao`** (`02`, `pares_sazonais_ocasiao`) resolve isso:
  - o par é o ciclo do ano anterior no bloco de mesmo rótulo de ocasião, na mesma ordem e
    posição;
  - de 2025 em diante o calendário se repete, e o par coincide com o `lag_sazonal`.
- **O efeito da ocasião muda de sinal entre categorias:**
  - PERFUMARIA cai à metade nas ocasiões: mediana de cerca de 1,5 milhão, contra 3,3 milhões
    sem ocasião;
  - PRESENTES sobe de cerca de 0,9 milhão para 3,5–5 milhões. A demanda migra para os kits.
- **Poucas linhas por ocasião:** cada uma tem 16 ciclos positivos desde 2019 (Natal tem 27),
  por isso o `min_child_samples` baixo (1–5).

## Desconto

- **Definição:** `desconto_medio_promo` é a média simples do desconto entre os SKUs da
  categoria com venda em linhas PROMO no ciclo. O app recebe desconto de 5% a 50% e avisa
  quando o valor sai do suporte do treino.
- **Regimes em PERFUMARIA:**

  | Período | Desconto |
  |---|---|
  | 2019–2020 | 40–45% fora das ocasiões e 12–20% nelas |
  | 2021–2025 | estável, de 15% a 25% |
  | 2026 | de 30% a 41%, sem aumento de volume visível |

- **Confusão com as ocasiões:** nas ocasiões a marca dá menos desconto e o volume cai.
  - A correlação geral é positiva (Spearman +0,47).
  - Sem ocasião, a correlação vai a −0,09.
  - O desconto bruto funciona como pista da ocasião, não como alavanca.
- **Tratamento adotado:** delta contra o par sazonal por ocasião (`delta_desconto_sazonal`)
  com restrição monotônica +1, declarada por nome em `monotone_constraints` e convertida por
  `resolve_restricoes_monotonicas`.
- **Régua:** a curva de resposta (`curva_desconto.json`, `training/curva_resposta.py`).
  - É a previsão com o desconto trocado de 5% a 50%, com o resto fixo.
  - Fica em volume relativo ao desconto realizado.
  - Em PERFUMARIA: 10% dá 84%, 20% dá 98,5%, 30% dá 102,4% e o volume fica plano acima
    disso.
- O D-30 SKU também usa restrição monotônica no desconto.

## Consultoras ativas

- **Realizadas:** consultoras distintas (`cd_consultora`) com item na venda filtrada do
  ciclo. O `01` grava a coluna `ativas` na `BASE_CATEGORIA_CICLO`.
  - Caíram de cerca de 750 mil por ciclo em 2024 para 700 mil em 2025 e 660 mil em 2026.
  - Explicam boa parte do nível: o baseline sazonal por consultora × realizadas melhora o de
    volume em quase todas as categorias (TOTAL 2025: de 12,8% para 7,3%; 2026: de 18,5% para
    13,3%).
- **Planejadas:** `product.otimizador_revista.ativas_eos_salva_vidas`, com
  `produto = 'forecast'` e a soma das 8 regiões mantidas. Essa soma bate com a linha
  `BRASIL`, exceto `EMPRESARIAS`; somar todas as linhas dobra o total.
  - Cobrem de 2024 a 2027, ciclos 1 a 19.
  - **Sem time travel:** a tabela é recriada de 45 a 67 vezes por mês e guarda só 7 dias.
    Não há o planejado que existia na origem da previsão.
  - **Erro do planejado contra o realizado:** +0,2% em 2024, +10,7% em 2025 e +7,6% em 2026.
    Os ciclos gravados antes do início superestimam de 10% a 18%.
  - **Anomalia em 202501:** as regiões somam 684 mil, contra 623 mil na linha `BRASIL`.
- **Convenção (a mesma do D-30):** alvo `y_por_cn = y / ativas`. O backtest multiplica de
  volta pelas realizadas e o app, pelas planejadas.
  - As métricas medem o modelo, não o erro do plano.
  - Com as planejadas, o baseline por consultora perde o ganho (TOTAL 15,1% em 2025 e 17,5%
    em 2026).

## Base de venda e alvo

- **Fonte:** `product.ciclos_faturados_skus.skus_faturados_br`.
  - `marca_item = 'NATURA'`; `marca_pedido <> 'AVON'`, com nulo tratado como NATURA.
  - `dc_re` não nula, fora de RE MOVIMENTAÇÃO, RE BIOSPHERA e RE EMPRESÁRIAS, comparado após
    normalização.
- **Granularidade:** `categoria_planejamento` nativa, ciclo × categoria, Brasil.
  - Os rótulos legados até 202220 são harmonizados.
  - NÃO INFORMADO e os demais legados são descartados, o que deixa 14 categorias.
- **Alvo:** `qt_vendida + cortes_vendidos`.
  - A participação dos cortes subiu de cerca de 5% para 17%.
  - Falta confirmar com o negócio se isso é ruptura ou registro mais completo.
- **Não usar:** `transvd_forecast`, `eos_d30_dp_transvdEnriched` (redireciona kits e perde
  PRESENTES) nem `categoria_planejamento_giuseppe`.

## Referências externas permitidas

Neste projeto, só o forecast D-30 SKU (`coedados-data-model-ml-aa-cb-natura-bra-d30` e
`-d30-forecast`) e o próprio repositório. O estudo de elasticidade agrupada está fora.

O pós-processamento do D-30 só limita a previsão a uma faixa em torno da média móvel
(de ¼ a 4×). Ele não corrige viés de nível.
