# Leitura de resultados: `compara_rodadas`, baselines e fator de viés

## Como o resultado chega

O Victor roda o `03_Train_Pipeline` da personalidade e, em seguida, o
`explore/compara_rodadas.ipynb`, com o widget `personalidades` apontando para ela. As saídas
ficam salvas no `.ipynb`, e o Claude pode lê-las sem acessar o Databricks. Basta extrair o
`text/html` e o `text/plain` das células de código com um script Python curto, usando
`.venv/bin/python`.

As seções do notebook:

| Seção | O que mostra |
|---|---|
| 2. Busca | Runs do `03` (`run_id`, início, campeão, `champ_wape`, `champ_bias`, versões Delta do `MODEL_INPUT` e do backtest). O `champ_*` é o CV (backtest inteiro), não as janelas |
| 3. Rodadas | `atual` é a última run com backtest. O widget `referencias` (lista) cria um par `(referência, atual)` por run escolhida |
| 4. Carga | Linhas de cada rodada (ex.: "versão 12, 102 linhas") |
| 5. Comparações | WMAPE (b), viés e baseline sazonal por janela, por janela e lag, e por janela e ano, com uma coluna `Δ pp vs <ref>` por referência (verde quando melhora) |
| 6. Importância e hiperparâmetros | Hiperparâmetros do campeão lado a lado. Ganho (% do total) e cortes por feature e por família; zero em vermelho indica feature não usada |
| 7. Curva de desconto | Volume relativo à previsão com o desconto realizado, para 10% a 50% de desconto, separado por grupo (todos, sem ocasião e com ocasião), com o suporte do treino e a parcela de curvas crescentes |

## Ordem de leitura

1. **Linhas:** as rodadas comparadas precisam ter as mesmas linhas por janela (em
   PERFUMARIA, 37 / 38 / 27). Se mudaram, o `01` rodou com um ciclo novo; anote a ressalva
   e, se precisar de rigor, rode a referência de novo.
2. **Janela e ano (seção 5):** WMAPE e viés de 2025 decidem; 2026 confirma; 2024 é otimista,
   porque se sobrepõe ao HPO.
3. **Por lag:** a melhora tem de aparecer no lag 4 e no lag 5. Melhora num lag só costuma
   ser ruído das cerca de 19 linhas por lag e ano.
4. **Viés:** o sinal e a estabilidade entre os anos importam tanto quanto o tamanho.
   - Viés que troca de sinal (−13 / −5 / +16%) indica regimes misturados ou feature fora do
     suporte.
   - Viés estável (−12 / −12 / −10%) indica nível, e aí a correção de viés funciona.
5. **Hiperparâmetros:** se forem idênticos aos da referência, a diferença vem só da
   mudança testada. Se o HPO trocou o modelo, cite isso no registro.
6. **Curva de desconto:**
   - deve ser crescente (100% com a restrição monotônica), sem degrau abaixo do desconto
     realizado e sem salto implausível acima dele (133% com 30% foi sinal de erro);
   - deve ser comparada com o suporte: fora dele, a curva é extrapolação da árvore.
7. **Importância:** a família "alvo" (lags e médias do alvo) costuma dominar. Quando a
   confusão com as ocasiões sai, o desconto cai de cerca de 20% para 7–10% do ganho, e isso
   é esperado.

## Os três baselines

Todos são sazonais, ou seja, o mesmo ciclo do ano anterior.

| Baseline | Onde | Uso |
|---|---|---|
| Em volume (`lag_sazonal`) | coluna "Baseline" da seção 5 do `compara_rodadas`, nas mesmas linhas da rodada | referência histórica do projeto. Erra 2024 pelo calendário adiantado |
| Por consultora × ativas realizadas | seção 7 do `ativas_consultoras` | comparação justa quando o alvo é por consultora, porque o backtest também usa as realizadas |
| Por consultora × ativas planejadas | seção 7 do `ativas_consultoras` | aproxima o que o app entregará; mostra quanto o plano de ativas custa |

Um modelo com alvo por consultora só "ganha do baseline" de verdade quando ganha do
baseline × realizado em 2025 e 2026.

## Fator de viés

- **Onde ver o fator:** `modeling.correcao_vies.janela_ciclos` liga a correção. O backtest
  (`MODEL_FULL_BACKTEST_<pers>`) ganha a coluna `fator_vies_<modelo>`, com o fator usado em
  cada linha. A run grava `fator_vies.json` (por `unique_id`, com `fator` e `linhas`), o
  fator que o app aplica.
- **Como se calcula:** em cada origem `c`, o fator é `Σ y ÷ Σ ŷ` das linhas do backtest com
  `c − janela < ds ≤ c`. Vale 1 enquanto a janela não está toda coberta, então, com 19
  ciclos e origens a partir de `ds` 135, a correção começa em 2025.
- **Como checar pelas métricas:** com viés `b` antes da correção, o fator esperado é cerca
  de `1 / (1 + b)`. Exemplo: com `b` = −12,1%, o fator é cerca de 1,14. Se o viés depois da
  correção ficar perto de 0 em 2025 e 2026 e 2024 ficar igual, a correção está funcionando
  como desenhado.
- **O que olhar no WMAPE:** a correção melhora o WMAPE à medida que o erro era nível. Se o
  WMAPE piorar com o viés indo a zero, o erro era de forma (pico mal posicionado), e o fator
  não ajuda.

## Registro do resultado

Cada rodada recebe, na própria entrada do `DECISIONS.md`, uma linha **Resultado** com:
- a run e a referência;
- WMAPE (b) e viés por ano, nos dois casos;
- os baselines;
- a leitura (por que passou ou não);
- a curva de desconto (por exemplo, quanto dá 30%).

A decisão do Victor entra como **Atualização**. A mesma síntese vai para a memória da
categoria.
