# Caso: Avon d-110 (14.3 → 18 → 16.4 LTS), 2026-12-08

Repositório `coedados-data-model-ml-aa-cb-avon-bra-vd-d110-forecast`, migração de um
forecast legado para o Igarapé, com comparação de MAPE/WAPE e bias contra o legado.

## Gatilho

A task `input_orchestrator` do `wf_avon_d110_igarape_scoring` falhou no
`DELETE FROM product_dev.avon_bra_vd_d110_forecast.forecast_avon_input`:

```
[DELTA_UNSUPPORTED_FEATURES_FOR_WRITE] ... requires writer table feature(s) that are
unsupported by this version of Databricks: inCommitTimestamp
```

O DDL não pedia `inCommitTimestamp`; a feature veio do compute que criou a tabela. As demais
tabelas do mesmo DDL (saídas de scoring, SHAP) provavelmente têm a mesma feature, então
subir só o cluster do orquestrador não bastava.

## Inventário

- 4 ocorrências de `spark_version: 14.3.x-scala2.12` em
  `resources/workflows/igarape/wf_igarape_{train,scoring}.yml`; os clusters de predição por
  personalidade herdam por âncora (`&scoring_single_node`, `&single_node_cluster`).
- Job do legado fora do bundle (`legado/wf_product_avon_eos_forecast_adhoc.yml`) em 15.4.

## Dependências

- `legado/data_preparation/notebooks/DataPreparation.py` e
  `legado/feature_engineering/notebooks/Featurization.py` (treino) rodam
  `pip install -r ../../requirements.txt` com numpy 1.24.4, pandas 2.2.2, scikit-learn 1.1.1.
- `igarape/forecast_app/pipelines/01_LegacyScoringIntercept.py` (scoring) importa o código do
  legado e instala só `igarape/forecast_app/requirements.txt` (`natura-ds-core`, `thefuzz`):
  no 14.3, o FE do scoring rodava com pandas 1.5.3 e o do treino com 2.2.2.
- numpy 1.24.4 e scikit-learn 1.1.1 não instalam em Python 3.12, o que bloqueava 16.4+.
- scikit-learn no FE: só import de `transformers.py`; o fit fica em `legado/training/`, fora
  do fluxo. lightgbm, optuna e shap: só `legado/training/`.
- Afetam valores de features: pandas, numpy, ruptures e statsmodels (`vnp_features.py`),
  thefuzz e Unidecode (`data_preparation/utils`).

## Primeira decisão (substituída)

- `spark_version` → `18.0.x-scala2.13` nos dois workflows (nome da imagem a confirmar pelo
  usuário).
- `legado/requirements.txt` sem pins de numpy, pandas, scikit-learn, mlflow, boto3, PyYAML,
  typing_extensions e sqlalchemy; demais mantidos (todos com wheel para 3.12).
- Descartados: 15.4 (mínimo, suporte até 08/2027); remover `inCommitTimestamp` e ficar no
  14.3 (suporte até 02/2027); subir só o `delivery_cluster`.

## Pendências entregues ao usuário

- Confirmar o nome da imagem; testar `natura-ds-core==0.2.0` (Nexus) em Python 3.12.
- Retreinar os champions no 18 LTS; comparar `FE_FEATURES_TRAIN_<p>` com as do 14.3;
  recalcular métricas contra o legado.
- Pontos de Spark 4.1 a observar: 15 `.cast("int"/"double")` e 24 `toPandas()`.

## Execução no 18 LTS: três falhas

1. Dataprep do legado: `CAST_OVERFLOW` em `taxonomia.py` (`id_agregado_eos` 10081929999
   convertido para `IntegerType`). Spark 4 liga o ANSI; no 14.3 o valor era truncado sem erro.
2. Featurization do legado: `ModuleNotFoundError: statsmodels` em `vnp_features.py`. O pacote
   vinha no 14.3 e não vem no 18; a remoção de pins não conferiu o sentido contrário.
3. `03_Train_Pipeline`: kernel não sobe (`pyarrow requires NumPy 2.0 or newer, found 1.26.4`).
   `natura-forecast-core==0.2.1` fixa `numpy==1.26.4` (0.2.3b1 pede `numpy<2.0.0`); o pyarrow
   do 18 exige numpy 2. O METADATA da lib estava no cache local do uv e teria mostrado isso no
   passo 3, antes do bump.

## Decisão final: 16.4 LTS

- `spark_version` → `16.4.x-scala2.12`: numpy 1.26.4 (o que a lib fixa), Python 3.12 (a
  redução de pins do legado continua válida), Spark 3.5 (ANSI desligado), grava
  `inCommitTimestamp`, suporte até 2028-05.
- Descartados: manter o 18 com `spark.sql.ansi.enabled=false` e `natura-forecast-core` com
  `--no-deps` (lib e mlforecast não testados com numpy 2); esperar versão da lib para numpy 2.
- `legado/requirements.txt` ganha `statsmodels==0.14.4`.

## Execução no 16.4: kernel ainda cai

- Mesma mensagem do pyarrow, agora sem troca de numpy: o `pip` atualizou o pyarrow porque o
  `ray` 2.61 (via `neuralforecast`) pede pyarrow novo, que exige numpy 2. A mensagem do
  cluster listou também `python-dateutil 2.9.0.post0 -> 4.0.0`, `packaging 24.1 -> 26.4`,
  `tornado 6.4.1 -> 6.6.2`.
- Correção: travar `numpy==1.26.4`, `pyarrow==15.0.2`, `python-dateutil==2.9.0.post0` e
  `packaging==24.1` em `igarape/forecast_app/requirements.txt`, `requirements-forecast.txt` e
  `legado/requirements.txt`. Simulação (`scripts/simulate_resolution.sh`): os quatro conjuntos
  resolvem (o `05_Predictions` instala depois `mlforecast==1.0.31`); `ray` cai para 2.52.1;
  tornado sobe para 6.6.2 (exigência do `neuralforecast` 3.2.0, aceita).
- Com essas mudanças, o treino rodou no 16.4.

## Pendências

- Voltar ao 18 quando o `natura-forecast-core` aceitar numpy 2 (refazer passos 3, 4.6 a 4.8).
- Comparar `FE_FEATURES_TRAIN_<p>` com as do 14.3 e recalcular métricas contra o legado.
