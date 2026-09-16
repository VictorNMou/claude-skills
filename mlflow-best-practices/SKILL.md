---
name: mlflow-best-practices
description: Melhores práticas de instrumentação MLflow pra treino de modelos clássicos (LightGBM/XGBoost/sklearn) — logar o artefato do modelo com signature, acompanhar curva de convergência por round/epoch, comparar candidatos com hiperparâmetro diferente, selecionar campeão via search_runs, e promover no Model Registry (UC) com aliases @champion/@challenger em vez de stages. Use ao criar ou revisar uma classe/pipeline de tracking MLflow, ao perguntar "como logar/comparar/selecionar o modelo treinado", ou ao notar que um pipeline de treino só loga métrica e parâmetro mas nunca o modelo em si.
---

# Melhores práticas de MLflow (modelos clássicos, não GenAI)

Conhecimento de referência sobre instrumentação MLflow pra treino "clássico" (regressão/
classificação tabular — LightGBM, XGBoost, sklearn), consolidado numa pesquisa real (10/09) que
serviu pra fechar um gap concreto: um pipeline de treino que já logava parâmetro/métrica direito,
mas **nunca logava o modelo em si** — nenhum artefato recuperável, nenhum jeito de servir/scorear
depois. Se você está revisando ou construindo uma classe de tracking MLflow, comece por aqui antes
de reinventar o vocabulário do zero.

Não confundir com avaliação de agente GenAI (`mlflow.genai.evaluate`, scorers, LLM-as-judge) — isso
é outro domínio, cobrado por skills de MLflow específicas de GenAI quando existirem no projeto. Aqui
é regressão/classificação tabular com métrica de negócio própria.

## 1. Log do artefato do modelo — o item mais fácil de esquecer

Métrica e parâmetro sem o modelo em si é meio caminho andado: sem o artefato, o melhor run é
irrecuperável — não dá pra servir, scorear em batch, nem auditar depois. Todo pipeline de treino
deveria terminar com uma chamada de `log_model`, mesmo que o registro formal no Model Registry (§5)
fique pra depois.

```python
import mlflow.lightgbm  # ou mlflow.xgboost / mlflow.sklearn

model_info = mlflow.lightgbm.log_model(
    modelo_treinado,          # o estimador real (ex.: LGBMRegressor), não um wrapper próprio
    name="model",              # API atual do MLflow — versões antigas usavam artifact_path=
    input_example=input_example,  # poucas linhas de X, já no MESMO formato usado no fit
    registered_model_name=None,   # só passa quando quer registrar no UC direto (ver §5)
)
model_info.model_uri  # "runs:/<run_id>/model" — recuperável mesmo sem registro no UC
```

**`input_example` sozinho já basta pra signature.** Passar `input_example` faz o MLflow chamar
`model.predict(input_example)` internamente e inferir o schema de entrada/saída sozinho — não
precisa montar `signature=infer_signature(...)` à parte. Isso é o que dá governança de schema pra
quem for consumir o modelo depois (job de scoring, endpoint) sem reabrir o código de treino.

**Cuidado com wrapper próprio vs. estimador nativo.** Se o código de treino usa uma classe wrapper
(ex.: uma classe própria que faz `.astype("category")` antes de chamar o `.fit()` do LightGBM), logue
o estimador NATIVO (`wrapper.model`, não o wrapper), e construa o `input_example` já **no formato que
o estimador nativo espera de verdade** (com a mesma conversão de tipo aplicada no fit) — senão a
signature inferida descreve um contrato diferente do que o modelo de fato usa, e o consumidor futuro
quebra silenciosamente.

**`mlflow.<flavor>.autolog()` é conveniente, mas cuidado com métrica duplicada.** Se o pipeline já
calcula métrica de negócio própria (WMAPE, por exemplo, em vez de só RMSE nativo), não ligue o
`autolog()` cru — ele loga a métrica nativa do framework com nome próprio, e ter as duas fontes
("nossa métrica" + "métrica do autolog") na mesma run confunde qual é a oficial pra seleção de
campeão. Prefira log manual da métrica de negócio + `log_model` explícito só pro artefato.

## 2. Curva de convergência (equivalente a "loss por epoch" fora de rede neural)

LightGBM/XGBoost com `eval_set` já calculam 1 valor de métrica nativa por round de boosting — só
não fica visível no MLflow a menos que você itere e logue cada ponto com `step`.

```python
evals_result = {}
modelo.fit(
    X_treino, y_treino,
    eval_set=[(X_val, y_val), (X_treino, y_treino)],   # validação PRIMEIRO
    eval_names=["validation", "train"],
    callbacks=[
        lightgbm.record_evaluation(evals_result),
        lightgbm.early_stopping(stopping_rounds=50, first_metric_only=True),  # ver nota abaixo
    ],
)

for nome_eval_set, metricas in evals_result.items():
    for nome_metrica, valores in metricas.items():
        for step, valor in enumerate(valores):
            mlflow.log_metric(f"{nome_eval_set}_{nome_metrica}_por_round", valor, step=step)
```

**Por que incluir o treino no `eval_set` quebra o early stopping se você não tomar cuidado**: o
critério default do LightGBM pra múltiplos `eval_set` é "só para quando TODOS pararem de melhorar".
A métrica de treino quase nunca para de melhorar (mais árvores sempre reduzem o erro sobre o próprio
dado de treino) — incluir o treino sem mais nada faria o modelo treinar até `n_estimators` completo,
nunca parando cedo de verdade. `first_metric_only=True` + colocar `validation` como PRIMEIRO item da
lista resolve isso: a decisão de parar volta a olhar só a validação, e você ainda ganha a curva
completa (treino + validação) pra visualizar convergência/overfitting lado a lado no MLflow UI.

XGBoost tem o equivalente via `evals_result()` (método do Booster, populado depois do `.train()` com
`evals=`). sklearn "clássico" (RandomForest, LinearRegression) não tem essa noção de "round" — não
force uma curva onde o algoritmo não itera.

## 3. Comparar candidatos com hiperparâmetro diferente — parent/child runs

Padrão oficial do MLflow pra HPO: 1 run PAI por estudo, 1 run FILHO (`nested=True`) por trial.

```python
with mlflow.start_run(run_name="hpo_study") as parent:
    def objective(trial):
        params = {...}  # amostrado pelo Optuna/etc.
        with mlflow.start_run(nested=True, run_name=f"trial_{trial.number}"):
            mlflow.log_params(params)
            score = treina_e_avalia(params)
            mlflow.log_metric("wmape", score)
            return score

    study = optuna.create_study(direction="minimize")
    study.optimize(objective, n_trials=20)
```

**O log tem que acontecer DENTRO do `objective`, a cada trial — nunca só no final do `study.optimize()`.**
Achado real de produção (10/09): um pipeline já usava esse padrão de parent/child em teoria, mas só
chamava `mlflow.log_*` DEPOIS que `study.optimize()` inteiro retornava (só o resumo final,
`study.trials_dataframe()`, como 1 artefato). Resultado: um HPO de 20 trials rodando havia quase 3h
ficou **completamente mudo no MLflow** o tempo todo — nenhum run novo aparecendo, indistinguível de
travado/deadlock (só deu pra confirmar que estava progredindo de verdade olhando métricas de CPU do
cluster, fora do MLflow). Regra prática: se o objective faz algo demorado (treina um modelo), o
`with mlflow.start_run(nested=True, ...)` tem que estar DENTRO da função objective, executado a cada
chamada — não um log em lote depois que tudo terminou. O resumo em lote (`trials_dataframe` como
artefato) continua útil como complemento, não substituto.

Isso já habilita o **Parallel Coordinates Plot** nativo da UI do MLflow (compara N hiperparâmetros ×
métrica final, visualmente, sem código extra) — abra a UI e use direto antes de construir qualquer
visualização própria.

**Guarde o histórico completo dos trials, não só o vencedor.** `study.trials_dataframe()` (Optuna) —
1 linha por trial com o hiperparâmetro amostrado e o resultado — logado como artefato de tabela
(`mlflow.log_table`) no run pai. Sem isso, não dá pra auditar depois se a busca de fato explorou o
espaço ou convergiu cedo demais — só o parâmetro vencedor fica visível.

## 4. Selecionar o campeão — programaticamente, não só olhando a UI

```python
def find_best_run(experiment_path, metric="test_wmape", ascending=True, filter_string=None):
    experiment = mlflow.get_experiment_by_name(experiment_path)
    ordem = "ASC" if ascending else "DESC"
    return mlflow.search_runs(
        experiment_ids=[experiment.experiment_id],
        filter_string=filter_string or "attributes.status = 'FINISHED'",
        order_by=[f"metrics.{metric} {ordem}"],
    )

melhor = find_best_run("/Shared/meu_projeto/experimento").iloc[0]
```

**Nunca escolha campeão por 1 número isolado sem checar estabilidade.** Um candidato com métrica de
teste ótima mas MUITO diferente da métrica de treino/validação (ex.: `train_wmape=0.32` vs.
`test_wmape=1.20`) é sinal de mudança de distribuição entre os splits, não de modelo bom — gatear a
seleção também por `|test_metric - train_metric| < limiar`, não só pelo valor absoluto do teste.

## 5. Model Registry — aliases, não stages

Stages (`Staging`/`Production`) estão deprecated no Unity Catalog. O padrão atual é **alias mutável**:

```python
mlflow.set_registry_uri("databricks-uc")  # senão cai no workspace registry (deprecated)

client = mlflow.tracking.MlflowClient(registry_uri="databricks-uc")
client.set_registered_model_alias("catalog.schema.nome_do_modelo", "challenger", nova_versao)

# depois de validar o challenger contra o champion (métrica + latência + qualquer critério de negócio):
client.set_registered_model_alias("catalog.schema.nome_do_modelo", "champion", nova_versao)
```

- Quem CONSOME sempre lê `models:/catalog.schema.nome@champion` — nunca muda o código quando o
  campeão troca, só reatribui o alias.
- **Nunca promova `@champion` automaticamente dentro do próprio pipeline de treino.** Todo run que
  termina bem deveria no máximo virar `@challenger` (candidato registrado, pronto pra comparação) —
  a promoção pra `@champion` é uma decisão separada, gateada por critério explícito (§4), tipicamente
  rodada depois de comparar `@challenger` contra `@champion` atual.
- 1 registered model POR segmento quando a arquitetura já é "1 modelo por categoria/segmento" (não 1
  nome só compartilhado) — cada segmento tem seu próprio histórico de versão e seu próprio par
  champion/challenger, promovidos independentemente.

## 6. Proveniência do dado (`log_input`)

Se a tabela fonte é sobrescrita a cada rodada do pipeline de dado (comum em pipelines batch com
`.write.mode("overwrite")`), sem isto fica impossível saber depois **qual estado exato da tabela**
treinou um modelo específico — reprocessar a fonte deixa runs antigos órfãos de proveniência.

```python
dataset = mlflow.data.from_pandas(df, source="catalog.schema.tabela_fonte")
mlflow.log_input(dataset, context="training")  # "training" / "test" / "scoring" conforme o papel
```

Guarda hash/schema do `df`, não o dado inteiro de novo (isso já vive no artefato de
treino/teste, se logado à parte).

## Checklist rápido pra revisar um pipeline de treino existente

- [ ] O modelo é logado (`log_model`) em TODO run, não só quando "der certo"/manualmente?
- [ ] `input_example` reflete o formato REAL passado ao `.fit()` (tipo categórico incluso, se houver)?
- [ ] Existe curva por round/epoch pra algum tipo de diagnóstico de convergência, quando o algoritmo
      suporta (LightGBM/XGBoost/redes neurais)?
- [ ] HPO usa parent/child runs, com o histórico completo de trials logado (não só o vencedor)?
- [ ] Existe uma função/rotina que seleciona campeão via `search_runs` (não só inspeção manual da UI)?
- [ ] A seleção de campeão gateia por estabilidade treino/teste, não só o número absoluto do teste?
- [ ] Promoção pra `@champion` é ato separado e explícito, nunca automático dentro do treino?
- [ ] Existe `log_input` vinculando o run à tabela fonte, se a fonte é sobrescrita entre rodadas?

## Fontes consultadas (10/09/2026)

- [mlflow.lightgbm — API Reference](https://mlflow.org/docs/latest/api_reference/python_api/mlflow.lightgbm.html)
- [Automatic Logging with MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/autolog/)
- [Tracking Hyperparameter Tuning with MLflow](https://mlflow.org/docs/latest/ml/getting-started/hyperparameter-tuning/)
- [Model Registry Workflows](https://mlflow.org/docs/latest/ml/model-registry/workflow/)
- [ML Dataset Tracking](https://mlflow.org/docs/latest/ml/dataset/)
- [ML Model Evaluation](https://mlflow.org/docs/latest/ml/evaluation/)

## Exemplo real de implementação

Ver `Forecast-categoria/src/modeling/mlflow_tracking_class.py` (`MLflowTracking.log_model`/
`log_training_curve`/`log_input_dataset`/`find_best_run`/`promote_alias`) e
`Forecast-categoria/src/modeling/lightgbm_training.py` (`LightGBMTrainer.treinar`, parâmetro
`registrar_uc`) pra uma implementação completa desses 6 itens sobre um pipeline LightGBM real —
inclusive os testes (`tests/test_modeling_lightgbm_training.py`, classes `TestTreinarPontaAPonta`)
mostrando como mockar cada chamada nova sem depender do MLflow real.
