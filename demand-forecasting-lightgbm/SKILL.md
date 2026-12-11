---
name: demand-forecasting-lightgbm
description: Metodologia pra forecast de demanda segmentado (por categoria/produto/região) com LightGBM — diagnosticar viés persistente vs. ruído, decidir modelo standalone vs. pooled/combinado, atacar limitação de extrapolação de árvore (alvo relativo), ajustar objective Tweedie via estimativa empírica de p, e consolidar múltiplos modelos finais num artefato só quando o registro formal está bloqueado. Use ao construir ou revisar um pipeline de forecast tabular com múltiplos segmentos, ao decidir se um segmento merece modelo próprio, ou ao investigar por que o erro de um segmento específico não melhora.
---

# Forecast de demanda segmentado com LightGBM

Metodologia consolidada de uma investigação real (2026-09, forecast de demanda por categoria de
produto) — cobre o ciclo completo: diagnosticar o tipo de erro antes de tentar corrigi-lo, decidir
a arquitetura certa (1 modelo por segmento vs. 1 modelo combinado), e as alavancas que realmente
funcionaram (e as que pareciam óbvias mas não funcionaram, com o porquê).

Contexto: 12 categorias de produto, 1 modelo LightGBM por categoria (`objective` default
`tweedie`, adequado pra demanda de varejo — right-skewed, muitos valores baixos, alguns picos).
Métrica primária WMAPE, secundária bias (`sum(pred-true)/sum(true)`).

## 1. Diagnosticar o erro antes de tentar corrigi-lo

Não trate "WMAPE alto" como 1 problema só — a causa muda a alavanca certa. Primeiro passo sempre:
rodar cross-validation com `n_splits>=3` (walk-forward) e olhar **`cv_bias_mean` E `cv_bias_std`
juntos**, não só a média.

- **`|cv_bias_std / cv_bias_mean| < 1`** → viés **persistente** (o mesmo sinal de erro se repete
  fold a fold) — real, vale a pena atacar com mudança de modelo.
- **`|cv_bias_std / cv_bias_mean| >= 1`** → viés **dominado por ruído** (o sinal de erro varia/
  inverte entre folds) — não é "consertável" via modelagem, é variância normal do processo.

Segundo passo: olhar a série bruta do segmento problemático direto na fonte (query SQL simples —
`SUM(target) GROUP BY periodo ORDER BY periodo`), não só a métrica agregada. Muita coisa que parece
"o modelo está ruim" na verdade é um padrão visível a olho nu na série:

- **Picos isolados sem tendência** (ruído/promoção pontual) → causa provável é a árvore "achatando"
  a previsão pra média por regularização, não falta de capacidade.
- **Queda ou alta real ano a ano no mesmo ponto do ciclo** (comparar o mesmo período em anos
  diferentes) → viés estrutural genuíno, candidato a alvo relativo (§3) ou hiperparâmetro Tweedie
  (§5).
- **Sazonalidade forte + tendência real ao mesmo tempo** → composto, geralmente mais difícil que
  qualquer 1 dos 2 sozinho (ver §3, por que alvo relativo pode piorar nesse caso).
- **Contagem de unidades ativas (SKU/produto/loja) mudando ao longo do tempo** → sinal de que o
  segmento é um "catch-all" com composição instável, não uma entidade de negócio estável — nesse
  caso, considere não investir em tuning por segmento, ver §4.

Terceiro passo, se o CV e o teste final divergirem muito: **desconfie do teste antes do CV**. Um
fold de teste único costuma ser pequeno (poucas dezenas de linhas) — muito mais ruidoso que a média
de 3+ folds walk-forward. Trate o CV como a métrica de decisão primária; o teste como confirmação,
não como veredito único.

## 2. Standalone vs. pooled/combinado — não é sobre tamanho de segmento

Intuição comum errada: "segmento pequeno sofre no modelo combinado, precisa de modelo próprio".
Achado real: **pooling ajuda segmento com padrão de demanda PARECIDO aos outros** (dinâmica
similar, independente de volume) e **piora segmento com dinâmica estruturalmente diferente**
(mais sazonal, mais promocional, mais intermitente) — inclusive segmentos de volume médio/alto
podem sofrer no combinado se a forma da demanda deles for atípica.

Comparação justa: rode standalone e pooled com **exatamente o mesmo hiperparâmetro** (nenhum HPO
de nenhum dos lados) — senão você não sabe se a diferença é "pooling ajuda" ou "HPO ajuda". Depois
de escolher, sample-weight balanceado por segmento (pra segmento de volume alto não dominar o
gradiente) resolve desbalanceamento de PESO na perda, mas não resolve diferença de FORMA do padrão
de demanda — não espere que ele "salve" um segmento estruturalmente diferente.

Pra enxergar isso, logue o breakdown por segmento do modelo combinado como artefato (1 linha por
segmento, WMAPE/bias sobre o fold de teste/CV) — o WMAPE agregado do combinado é ponderado por
volume, esconde segmento pequeno sofrendo atrás de segmento grande indo bem.

## 3. Limitação de extrapolação de árvore + "alvo relativo"

Árvore de decisão prevê sempre uma média de valor visto no treino (valor de folha) — nunca
extrapola além da faixa histórica. Isso é a causa mais provável de viés **persistente e na mesma
direção** (sistematicamente sub ou sobre-prevendo) quando o segmento tem tendência real (secular
ou sazonal-com-deslocamento).

Ataque: treinar sobre `target / target_avg_movel_N` (razão pro nível médio recente, `N` ciclos) em
vez do valor bruto — a árvore só aprende o desvio, numa faixa estreita em torno de 1.0; a
extrapolação de verdade fica com a média móvel (aritmética simples, sem limitação de faixa).
Sempre reconstruir (`previsto_relativo * referência`) antes de calcular métrica, nunca comparar na
escala relativa.

**Quando funciona**: segmento com tendência real e relativamente estável (sem sazonalidade forte
competindo).

**Quando falha catastroficamente**: segmento com sazonalidade forte + tendência real ao mesmo
tempo. A razão amplifica as duas fontes de variação juntas em vez de separar 1 da outra — pode
piorar o WMAPE em 2-9x. Se isso acontecer, não é bug, é a interação errada de mecanismo (não
adianta só trocar hiperparâmetro do modelo, o problema é a transformação do alvo em si).

`N` (janela de referência) importa: janela curta reage mais rápido a uma mudança de nível
sustentada (bom pra segmento pequeno/volátil), janela longa suaviza mais mas fica lenta pra
acompanhar queda/alta — teste as duas antes de descartar a técnica inteira por causa de 1 janela
só.

**Cuidado ao logar o modelo**: quando essa transformação está ligada, o modelo REGISTRADO prevê na
escala RELATIVA — qualquer consumidor fora do pipeline de treino (scoring, serving) precisa saber
disso e multiplicar pela referência antes de usar a previsão.

## 4. Correção de viés pós-hoc — alternativa mais barata, mas cuidado onde estimar o fator

Ideia: em vez de mudar o que o modelo aprende, aplicar 1 fator multiplicativo
(`soma(target) / soma(previsto)`) na saída. **Armadilha real**: se o fator é estimado sobre o
próprio conjunto de TREINO (previsão do modelo já ajustado nos dados que ele viu), o resultado
tende a ficar perto de 1.0 (o modelo já se ajusta bem in-sample) — não reflete o viés real fora da
amostra, que é onde o problema de fato está. Isso pode até fazer o fator empurrar na direção
ERRADA se a relação treino→validação não for estável (típico de segmento com alta variância entre
folds). Se for usar essa técnica, estime o fator sobre um fold de validação genuíno, não sobre o
próprio treino.

**Forma que funcionou (fator por origem, simulado no backtest)**: com backtest walk-forward de
origens rolantes, o fator de cada origem `c` é `soma(real) / soma(previsto)` das linhas do próprio
backtest com `c − janela < período ≤ c` — previsões feitas em origens anteriores, de todos os
horizontes, para períodos já realizados em `c`. Só usa o que existiria na hora de prever, então a
métrica do backtest corrigido é a que a produção terá; o fator de produção é a mesma conta sobre a
última janela. Fator 1 enquanto a janela não estiver toda coberta. Janela de 1 ano completo
equilibra a sazonalidade (uma janela curta muda de valor conforme pegue ou não um pico sazonal).

**Pré-condição**: o viés precisa ser **estável** entre os anos (mesmo sinal, tamanho parecido). Com
viés que troca de sinal ano a ano, o fator aprendido num ano piora o seguinte — primeiro estabilize
o viés (ex.: normalizar o alvo pelo driver de nível, §3) e só então corrija o nível. Caso real:
viés de −12% estável → fator ≈ 1,13, WMAPE de validação 13,1% → 9,5% e de teste 11,8% → 9,4%,
com viés perto de 0; o mesmo fator, antes da normalização (viés −13% / −5% / +16%), teria piorado
o último ano.

## 5. HPO (Optuna/busca automática) perde pra hiperparâmetro fixo em segmento com pouco dado

Achado replicado: busca de hiperparâmetro (walk-forward CV como objetivo) tende a escolher
configuração menos regularizada que parece boa no fold de validação mas não generaliza pro teste
final — clássico overfitting na escolha do hiperparâmetro, não só no modelo. Isso persiste mesmo
depois de apertar o espaço de busca (tetos mais conservadores de complexidade). Segmento grande
(mais linha de treino) tolera melhor; segmento pequeno quase sempre perde pro hardcoded.

**Mitigação prática**: definir um piso de volume de linha abaixo do qual a busca é pulada
automaticamente (cai pro hiperparâmetro fixo mesmo com a busca "ligada") — evita ter que decidir
segmento por segmento na mão. Mesmo acima do piso, trate qualquer ganho de HPO que não se confirme
no teste final como não confiável — não adote só por causa de 1 execução.

## 6. Tweedie: estime `variance_power` (p) empiricamente quando houver réplicas; senão, grade

`objective="tweedie"` (variância ∝ média^p) costuma ser o ganho isolado mais barato pra demanda de
varejo (right-skewed, muitos zeros/valores baixos) — comparado a `regression`/L2 puro, ganho
relativo de WMAPE de ~20% é plausível só de trocar o objective, sem nenhum tuning.

Depois de trocar o objective, **não adivinhe a direção de `p`** — estime da própria distribuição:
agrupe o alvo por alguma dimensão natural (região, loja, canal — qualquer partição com volume
suficiente por grupo) e regrida `log(variância_do_grupo) ~ p · log(média_do_grupo)`; o coeficiente
angular é uma estimativa empírica de `p`. Exclua grupos de escala muito diferente do resto (outlier
de volume distorce a regressão) e grupos com pouco dado.

Dois cuidados na estimativa:
- **Viés da variância amostral em grupos pequenos**: `E[log s²] < log σ²`, e os grupos pequenos
  costumam ser também os de média baixa — isso empina a reta (num teste sintético, p verdadeiro
  1,6 saiu 1,9). Corrija dividindo `s²` por `exp(ψ(g) − log g)`, com `g = (n − 1)/2` e `ψ` a
  digamma (`scipy.special.digamma`).
- **A regressão exige grupos que meçam ruído, não nível**: os grupos precisam ser réplicas do
  mesmo processo (lojas, regiões, SKUs parecidos). Numa **série única** (um segmento agregado,
  um ponto por período), agrupar por ano × evento sazonal mede diferença de nível entre eventos
  e tendência, não a variância condicional — a estimativa sai sem sentido (caso real: p̂ = −0,35,
  IC −1,03 a 0,33) e o resíduo do backtest tem linhas de menos para salvar. Nesse caso, **decida
  por grade fixa** (ex.: 1,2 / 1,4 / 1,8, uma rodada por valor com o HPO refeito) pelo WMAPE do
  período de validação. Se o viés ficar igual com qualquer `p`, ele não vem da perda — trate com
  §4, não com `p`.

Contra a intuição: segmento com picos isolados nem sempre quer `p` baixo (mais "tipo Poisson",
contagem/intermitente) — às vezes o ganho real vem de `p` ALTO (mais "tipo Gamma", contínuo,
right-skewed suave), se a variância cresce mais rápido que a média ao quadrado entre os grupos.
Confie na regressão, não na intuição visual da série.

Restrições técnicas do LightGBM: `1 <= p < 2` estrito (erro explícito se `p=2.0` exato). Se a
regressão empírica apontar `p>=2`, o mais perto que dá é `p=1.99`; não force via `objective=gamma`
como substituto de `p=2` — `gamma` exige alvo estritamente positivo, quebra se o alvo tiver zeros
legítimos (comum em séries de demanda com ruptura/sem venda em algum recorte).

Ganho típico: pode variar de "irrelevante" (segmento sem estrutura, ruído puro) a "~30% de WMAPE"
(segmento com sazonalidade forte + variância heterocedástica clara) — vale testar em todo segmento
antes de assumir que não há ganho, mas não espere o mesmo tamanho de ganho em todos.

## 7. Segmento "catch-all"/heterogêneo — não confunda instabilidade de composição com problema de modelo

Se um segmento é definido como "tudo que não se encaixa em outra categoria" (ou equivalente —
composição de itens que muda por decisão de negócio, não por sazonalidade), meça a contagem de
itens/unidades ativas ao longo do tempo antes de investir em tuning. Uma queda ou alta consistente
nessa contagem é sinal de que o "segmento" não é uma entidade estável — o modelo está tentando
aprender uma distribuição que se move por decisão de catalogação, não por dinâmica de demanda.
Nesse caso, a resposta certa costuma ser simplificar (pooled, sem tratamento especial) em vez de
otimizar algo cujo significado nem está claro.

## 8. Grão de treino tem que ser igual ao grão de scoring

Tentação comum: "vamos desagregar pra unidade mais fina (SKU, item, loja) pra ganhar mais linha de
treino, sem incluir a unidade como feature". Não funciona: linhas com features idênticas e targets
diferentes (a fatia de cada unidade) não ensinam nada ao modelo sobre POR QUE o valor varia — na
melhor hipótese ele aprende a média por unidade daquele contexto, não o total do segmento. E pra
reconstituir o total de volta seria preciso multiplicar pela contagem de unidades ativas no período
FUTURO — informação que normalmente não existe de forma confiável no momento do scoring (lançamento/
descontinuação de item). Se o grão de scoring é agregado, o grão de treino tem que ser agregado
também — "mais dado" desagregando quebra essa correspondência, não é um lunch gratuito.

## 9. Consolidar modelos heterogêneos num artefato só quando registro formal está bloqueado

Config final realista raramente é "1 modelo pra tudo" — geralmente é uma mistura (pooled pra
maioria + standalone com hiperparâmetro dedicado pros segmentos estruturalmente diferentes).
Registrar N modelos separados num model registry governado (Unity Catalog, MLflow Model Registry)
exige permissão de escrita que pode não estar disponível. Alternativa: empacotar todos os
sub-modelos treinados num único `mlflow.pyfunc.PythonModel` que roteia a previsão por uma coluna
de segmento (dict `segmento -> modelo`, fallback pro modelo pooled quando o segmento não tem
tratamento dedicado), e logar via `mlflow.pyfunc.log_model(python_model=..., input_example=...)`
**sem** passar `registered_model_name` — isso loga só como artefato do run
(`runs:/<run_id>/model`, ou `models:/m-<id>` no MLflow 3.x "Logged Model"), sem nunca chamar
`register_model`/exigir a permissão bloqueada. Quem for consumir carrega direto via
`mlflow.pyfunc.load_model(uri)`.

## 10. Disciplina de comparação — 1 variável por vez

Toda comparação (pooled vs. standalone, `p` do Tweedie, janela do alvo relativo, hiperparâmetro
solto vs. apertado) só é interpretável se isolar exatamente 1 mudança por teste. Mudar 2+
hiperparâmetros junto (ex.: regularização E objective ao mesmo tempo) torna impossível saber qual
foi a causa do resultado — mesmo quando o resultado final é bom. Prefira uma sequência de testes
pontuais e bem registrados (o que mudou, por que, resultado) a uma busca automática que otimiza
tudo de uma vez sem deixar rastro do porquê.
