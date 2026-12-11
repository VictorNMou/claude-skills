---
name: natura-databricks-runtime-bump
displayName: Bump do Databricks Runtime em repositórios Natura
description: Roteiro para subir o Databricks Runtime (spark_version) dos job clusters de um repositório Natura com Asset Bundle (resources/workflows, bundle_cfg) — versão mínima pela feature Delta, escolha do LTS (inclusive pelo numpy exigido pelas libs natura-*), auditoria de pins, wheels e pacotes que saíram do runtime, simulação do pip install, trava das libs base do runtime, riscos de código (ANSI do Spark 4), consistência treino/scoring, edição e validação. Use quando um job falhar com DELTA_UNSUPPORTED_FEATURES_FOR_WRITE ou "requires reader/writer table feature(s) unsupported by this version", quando um runtime estiver perto do fim de suporte, quando o usuário pedir "subir o runtime", "bump do DBR", "atualizar o spark_version", ou quando, depois de um bump, aparecer "Kernel exited" com "pyarrow requires NumPy 2.0", "Some core package versions have changed", CAST_OVERFLOW ou ModuleNotFoundError de um pacote que vinha no runtime.
version: v1.1
author: Victor (forecast Avon d-110)
source: INTERNAL
tags:
  - databricks
  - runtime
  - asset-bundle
  - delta
  - dependencias
categories:
  - ENGENHARIA_ML
domains:
  - PIN
runsScripts: true
---

# Bump do Databricks Runtime em repositórios Natura

## Objetivo

Trocar o `spark_version` dos job clusters de um repositório com Databricks Asset Bundle sem
quebrar o `pip install` dos notebooks, sem deixar treino e scoring em runtimes diferentes e
com uma lista explícita do que o usuário precisa validar no workspace.

## Restrições do ambiente

- O Claude não acessa o Databricks nesta máquina (`seguranca/bloqueio-databricks.md`). Não
  rode `databricks ...`, não consulte tabelas. Peça ao usuário o que depende do workspace
  (propriedades da tabela, lista de runtimes, teste de `pip install`).
- O Nexus da Natura (`nexus.mgt.naturacloud.com`) está fora da lista de rede. Pacotes
  `natura-*` não podem ser verificados daqui: registre como pendência do usuário.
- O PyPI (`pypi.org`) é acessível: use para checar wheels e simular resoluções.
- As dependências declaradas dos pacotes `natura-*` podem ser lidas offline no cache do uv,
  quando o pacote já foi instalado localmente alguma vez:
  `grep -E '^Requires-(Dist|Python)' ~/.cache/uv/archive-v0/*/natura_<pacote>-<versão>.dist-info/METADATA`.
  O cache é só leitura no sandbox: para rodar `uv`, use `UV_CACHE_DIR=$TMPDIR/...`.
- Tarefa não trivial: apresente o plano e espere aprovação antes de editar (CLAUDE.md global).

## Roteiro

### 1. Inventário

```bash
grep -rn "spark_version" resources/ bundle_cfg/ databricks.yml legado/ 2>/dev/null
grep -rnE "^\s*-?\s*job_cluster_key:|new_cluster: &|<<: \*" resources/
```

- Anote cada ocorrência e quais clusters herdam por âncora YAML (`&nome` / `<<: *nome`):
  só a definição da âncora precisa mudar.
- Anote o runtime de jobs de referência fora do bundle (ex.: job do legado). Um runtime onde
  o código já roda em produção é evidência de compatibilidade.

### 2. Versão mínima

- Se o gatilho for erro de feature Delta, a feature está na mensagem
  (`requires writer table feature(s) ...: inCommitTimestamp`). Leia a versão mínima na
  tabela de compatibilidade (`references/runtimes.md`, e confirme na página oficial se a
  data da referência for antiga).
- Peça ao usuário `SHOW TBLPROPERTIES <tabela>` em todas as tabelas que o job grava: as
  criadas pelo mesmo DDL/compute costumam ter as mesmas features. Isso decide se basta um
  cluster ou se todos os clusters que gravam precisam subir.
- Features podem ser ativadas automaticamente pelo compute que criou a tabela (warehouse
  SQL, serverless, runtime novo), mesmo sem estar no DDL.

### 3. Versão alvo

Escolha entre: (a) a mínima, (b) o LTS mais novo. Critérios:

| Critério | Pesa para |
|---|---|
| Fim de suporte próximo da mínima | LTS mais novo |
| Pins de requirements sem wheel para o Python do alvo | mínima, ou atualizar pins (passo 4) |
| Troca de Spark major (3.5 → 4.x), Scala 2.12 → 2.13, JDK | mínima, se não houver tempo de validar |
| Projeto em comparação de paridade com uma referência | mudar tudo de uma vez e revalidar a métrica |
| Lib `natura-*` (ou outra instalada por `%pip`) fixa `numpy<2` ou `numpy==1.x` | runtime com numpy 1.x (16.4 LTS ou anterior) |

Antes de recomendar, leia o `Requires-Dist` das libs `natura-*` de cada requirements (ver
Restrições). Uma lib com `numpy<2` não roda num runtime com numpy 2 (17+): o `pip` rebaixa o
numpy, o pyarrow do runtime deixa de importar e o kernel do notebook não sobe. Nenhuma
trava resolve isso, só a escolha do runtime ou uma versão nova da lib.

Apresente a tabela de LTS (versão, Spark, Python, fim de suporte) e a recomendação.

### 4. Auditoria de dependências

```bash
grep -rnE "%pip install|!pip install|pip install -r" --include='*.py' --include='*.ipynb' .
find . -name "requirements*.txt" -not -path "./.venv/*"
```

1. Para cada notebook executado pelos jobs (`notebook_path` nos YAML), registre o que ele
   instala. Procure notebooks que importam código de outra pasta sem instalar o
   `requirements.txt` dela: esses rodam com as versões do runtime, enquanto outros notebooks
   do mesmo fluxo usam os pins. Isso é uma inconsistência treino/scoring que já existe e deve
   ser reportada.
2. Liste os imports reais do código executado no fluxo:
   ```bash
   grep -rhoE "^\s*(import|from) [a-zA-Z_][a-zA-Z0-9_]*" <pastas do fluxo> \
     | sed -E 's/^\s*(import|from) //' | sort | uniq -c | sort -rn
   ```
   (zsh: sempre entre aspas os globs de `--include='*.py'`.)
3. Classifique cada pin:
   - **Vem no runtime alvo** (numpy, pandas, scikit-learn, mlflow, boto3, PyYAML, pyarrow,
     typing_extensions, sqlalchemy… conferir na lista do alvo): candidato a sair do pin, para
     que todos os notebooks usem a mesma versão. As libs base do item 7 voltam como trava.
   - **Externo e importado no fluxo**: mantém pin; checar wheel.
   - **Externo e só importado fora do fluxo** (ex.: treino legado): mantém, mas não bloqueia.
   - **Sem import**: registre; remover só se o usuário pedir.
4. Checagem de wheels para o Python do alvo:
   ```bash
   scripts/check_wheels.sh 3.12 caminho/requirements.txt
   ```
   O script consulta a API JSON do PyPI (não instala nada) e informa, por pacote pinado, se
   há wheel `cp<ver>`, `abi3` ou `py3-none-any` para Linux.
5. Se o alvo troca o major do numpy (1.x → 2.x), confira extensões compiladas de pacotes
   pinados antigos: baixe a wheel para `$TMPDIR` e veja se o `.pyx`/`.so` usa a API C
   (`cimport numpy`, `_ARRAY_API`). Só `import numpy` em Python é compatível.
6. Pacotes que saem do runtime: compare os imports de terceiros do fluxo (item 2) com a
   lista de bibliotecas do runtime alvo. Todo import que vinha no runtime antigo e não está
   no novo precisa de pin no requirements do notebook que o importa (ex.: `statsmodels`
   vinha no 14.3 e não vem no 18). Ao remover pins "que vêm do runtime", faça a mesma
   conferência no sentido contrário.
7. Trave as libs base do runtime em cada requirements instalado por `%pip`/`!pip`: `numpy`,
   `pyarrow`, `python-dateutil` e `packaging`, com as versões do runtime alvo
   (`references/runtimes.md`). Sem a trava, o `pip` atualiza essas libs quando uma
   dependência transitiva pede versão mais nova (ex.: `ray` novo via `neuralforecast` puxa
   pyarrow 26, que exige numpy 2). O kernel cai com `pyarrow requires NumPy 2.0` e a
   mensagem `Some core package versions have changed (...)` lista o que mudou. Comente no
   arquivo que as travas acompanham o `spark_version`.
8. Simule o `pip install` de cada requirements no runtime alvo, com as libs base travadas:
   ```bash
   printf 'numpy==1.26.4\npyarrow==15.0.2\npython-dateutil==2.9.0.post0\npackaging==24.1\n' > $TMPDIR/base.txt
   scripts/simulate_resolution.sh 3.12 $TMPDIR/base.txt caminho/requirements*.txt
   ```
   O script usa `uv pip compile` (Linux x86_64) e troca os `natura-*` pelas dependências do
   cache do uv. Um conflito (ex.: `neuralforecast==3.2.0 depends on tornado>=6.5.5`) indica
   uma lib base que o `pip` vai trocar: se for aceitável, tire-a das travas e registre; se
   não, ajuste o pin que causa o conflito. O `pip` real mantém o que já está instalado quando
   atende, então a simulação é o cenário mais agressivo. Notebooks que instalam pacotes em
   duas etapas (ex.: `%pip install -r ...` e depois `!pip install mlforecast==1.0.31`) devem
   ser simulados com a combinação final.

### 5. Riscos de código

```bash
D="<pastas executadas pelo fluxo>"
grep -rhoE "\.iteritems\(|np\.(float_|NaN|int|bool|object)\b|is_categorical_dtype|line_terminator|\.append\(|toPandas\(|applyInPandas|pandas_udf|\.cast\(\"[a-z]+\"\)|_jvm|sparkContext" $D | sort | uniq -c
```

- pandas 2 / numpy 2: APIs removidas (`iteritems`, `DataFrame.append`, `np.NaN`, `np.float_`).
- Spark 4.x (DBR 17+): o modo ANSI vem ligado por padrão. Cast com overflow, divisão por
  zero e cast de string inválida passam a falhar (`CAST_OVERFLOW`, `DIVIDE_BY_ZERO`) em vez
  de truncar ou devolver nulo. Código de legado com `.cast("int")`/`IntegerType()` em ids
  é o caso típico. Em port fiel, a saída é `spark.sql.ansi.enabled: "false"` no
  `spark_conf` de todos os clusters, ou um runtime com Spark 3.5. Não troque o cast: muda
  os ids em relação à referência.
- Spark 4.x: também `toPandas()`, UDFs com Arrow e as mudanças listadas nas release notes
  do alvo. Liste os pontos encontrados como "a validar", sem alterar a lógica.
- Scala 2.13 / JDK 21: só importa se houver JARs ou chamadas `_jvm`.
- Projetos em port fiel (migração de legado): não mude lógica; reporte.

### 6. Consistência treino/scoring

- Suba treino e scoring juntos. Modelos e pré-processadores serializados (MLflow/pickle) num
  runtime podem não carregar, ou mudar, em outro com scikit-learn/numpy diferentes.
- Inclua no plano o retreino dos modelos no runtime novo antes do primeiro scoring.

### 7. Edição

- Troque o `spark_version` em todas as ocorrências do inventário. Formato
  `<major>.<minor>.x-scala<2.12|2.13>`. A partir do 17, só há imagem Scala 2.13.
- O nome exato da imagem não aparece nas release notes. Peça ao usuário para confirmar com
  `databricks clusters spark-versions | grep "^<major>"` ou no seletor de runtime. Nome
  errado só falha na criação do cluster, não no `bundle validate`.
- Atualize os requirements conforme a classificação do passo 4, com um comentário curto no
  topo dizendo quais pacotes vêm do runtime e por quê.
- Não altere o runtime de jobs fora do bundle sem pedido explícito.

### 8. Registro e entrega

- `DECISIONS.md`: decisão, razão (feature/versão mínima, fim de suporte, wheels), alternativas
  descartadas e efeito (retreino, validações, pendências como `natura-*` e nome da imagem).
- Revise o `git diff`, sugira mensagem de commit; não commite.
- Entregue a lista de validação do usuário:
  1. Confirmar o `spark_version`.
  2. Testar `%pip install` dos pacotes `natura-*` num cluster do runtime alvo.
  3. Deploy do bundle; rodar treino e depois scoring com o mesmo cenário. Depois de corrigir
     uma falha, prefira um run novo: o repair usa a definição atual do job (depois do
     deploy), mas não roda de novo as tasks já concluídas, que ficam no runtime antigo.
  4. Comparar as tabelas de features novas com as do runtime antigo, nos produtos do topo
     do pareto, antes de comparar métricas.
  5. Recalcular as métricas (MAPE/WAPE, bias) contra a referência.

## Falhas comuns depois do bump

| Sintoma | Causa | Correção |
|---|---|---|
| `DELTA_UNSUPPORTED_FEATURES_FOR_WRITE ... inCommitTimestamp` | runtime abaixo do mínimo da feature | passo 2 |
| `Kernel exited` + `pyarrow requires NumPy 2.0 or newer, found 1.26.4` | lib com `numpy<2` num runtime com numpy 2, ou `pip` trocou o pyarrow | passo 3 (runtime) e passo 4.7 (travas) |
| `Some core package versions have changed (...)` | dependência transitiva atualizou lib base | passo 4.7 e 4.8 |
| `CAST_OVERFLOW` / `DIVIDE_BY_ZERO` em código que rodava antes | ANSI ligado no Spark 4 | passo 5 |
| `ModuleNotFoundError` de pacote que nunca teve pin | pacote saiu do runtime | passo 4.6 |

## Referências

- `references/runtimes.md`: LTS suportados, versões de Python/bibliotecas, versões mínimas
  por feature Delta e fontes.
- `references/caso-avon-d110.md`: aplicação no repositório Avon d-110 (14.3 → 18 → 16.4 LTS).
- `scripts/check_wheels.sh`: checagem de wheels no PyPI.
- `scripts/simulate_resolution.sh`: simulação do `pip install` com as libs base travadas.
