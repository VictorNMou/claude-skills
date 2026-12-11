# Databricks Runtime: LTS e features Delta

Levantado em 2026-12-08. Confirme nas páginas oficiais se a data estiver distante.

## LTS suportados (não-ML)

| LTS | Spark | Python | Scala | Lançamento | Fim de suporte |
|---|---|---|---|---|---|
| 18 | 4.1.0 | 3.12.3 | 2.13 | 2026-06-10 | 2029-06-10 |
| 17.3 | 4.0.0 | não verificado | 2.13 | 2025-10-22 | 2028-10-22 |
| 16.4 | 3.5.2 | 3.12.3 | 2.12 ou 2.13 | 2025-05-09 | 2028-05-09 |
| 15.4 | 3.5.x | 3.11 | 2.12 | 2024-08-19 | 2027-08-19 |
| 14.3 | 3.5.0 | 3.10 | 2.12 | 2024-02-01 | 2027-02-01 |

Bibliotecas pré-instaladas relevantes (release notes; algumas lidas de resumo da página):

| LTS | pandas | numpy | scikit-learn | pyarrow |
|---|---|---|---|---|
| 18 | 2.2.3 | 2.1.3 | 1.6.1 | 21.0.0 |
| 16.4 | 1.5.3 | 1.26.4 | 1.4.2 | 15.0.2 (não verificado) |
| 15.4 | 1.5.3 | 1.23.5 | 1.3.0 | — |
| 14.3 | 1.5.3 | 1.23.5 | 1.3.0 | — |

Libs base lidas das mensagens de erro de clusters reais (`Some core package versions have
changed (<pacote>: <runtime> -> <instalado>)`), usadas como travas nos requirements:

| LTS | numpy | python-dateutil | packaging | tornado |
|---|---|---|---|---|
| 18 | 2.1.3 | 2.9.0.post0 | — | 6.5.1 |
| 16.4 | 1.26.4 | 2.9.0.post0 | 24.1 | 6.4.1 |

Pacotes que saíram: `statsmodels` vinha no 14.3 (0.14.0) e não vem no 18 LTS. No 16.4 não
foi verificado (o caso d-110 fixou `statsmodels==0.14.4`).

Modo ANSI: desligado por padrão até o Spark 3.5 (16.4 LTS e anteriores), ligado a partir
do Spark 4 (17.3 e 18 LTS).

Mudanças de comportamento do 18 LTS citadas nas release notes: JDK 21 padrão; UDFs Python
do UC usam Arrow (TIMESTAMP sem tzinfo); `BinaryType` → `bytes`; time travel além de
`deletedFileRetentionDuration` bloqueado; `NATURAL JOIN` case-insensitive;
`CREATE OR REPLACE TABLE` mantém comentários; Avro fast reader ligado (risco de OOM).

## Versão mínima por feature Delta

Tabela "Delta Lake features and required Databricks Runtime versions":

| Feature | Tipo | Runtime mínimo |
|---|---|---|
| In-commit timestamps (`inCommitTimestamp`) | writer (minWriterVersion 7) | 15.4 LTS |
| Row tracking | | 14.3 LTS |
| Deletion vectors | | todos os suportados |
| Column mapping | | todos os suportados |
| Change data feed | | todos os suportados |
| Catalog commits (Beta) | | 16.4 (ler/escrever/criar); 18.0 (ativar/desativar) |

Feature só de writer: runtimes abaixo do mínimo leem a tabela, mas falham em
`INSERT`/`DELETE`/`MERGE`/`saveAsTable(append)`.

## Compatibilidade de pins comuns com Python 3.12

- `numpy` < 1.26 e `scikit-learn` 1.1.x: sem wheel para 3.12.
- Com wheel para 3.12 (verificado no PyPI): thefuzz 0.22.1, Unidecode 1.3.8, ruptures 1.1.9,
  absl-py 2.1.0, lightgbm 4.2.0, optuna 2.8.0, shap 0.47.2, openpyxl 3.1.2, s3fs 2024.3.1,
  unicode 2.9.
- `ruptures` 1.1.9: extensões Cython sem API C do numpy; compatível com numpy 2.
- `optuna` 2.8.0 depende de SQLAlchemy sem teto; pode não importar com SQLAlchemy 2.x.
- `natura-forecast-core` 0.2.1 fixa `numpy==1.26.4` e 0.2.3b1 pede `numpy<2.0.0` (lido do
  METADATA no cache do uv): não roda em runtime com numpy 2 (17.3 e 18 LTS).
- `neuralforecast` 3.2.0 exige `tornado>=6.5.5`: no 16.4 o tornado sobe de 6.4.1 para 6.6.2.
- `ray` mais novo (2.61) puxa pyarrow 26 (exige numpy 2); com pyarrow travado o resolvedor
  escolhe `ray` 2.52.1.

## Fontes

- https://docs.databricks.com/aws/en/tables/features/feature-compatibility
- https://docs.databricks.com/aws/en/release-notes/runtime/
- https://docs.databricks.com/aws/en/release-notes/runtime/18
- https://docs.databricks.com/aws/en/release-notes/runtime/16.4lts
- https://docs.databricks.com/aws/en/release-notes/runtime/15.4lts
