RODADA_RELATORIO = 'atual'
PASTA_RELATORIOS = os.path.abspath('relatorios/transvd')
BASELINES_RELATORIO = {'baseline': 'ref_plano', 'baseline_cn': 'ref_plano_ativas'}
JANELA_ANTERIOR = 'anterior'
SUFIXO_CN = '_por_cn'
FAMILIAS_RELATORIO = [
    ('desconto', ('delta_desconto', 'desconto_')),
    ('referência', ('ref_plano', 'n_skus_sem_historico', 'idade_ref', 'parcela_lancamento')),
    ('plano comercial', ('n_skus_', 'delta_progressiva', 'razao_concorrencia')),
    ('ocasião', ('flag_', 'inicio_', 'fim_', 'pos_', 'posicao_', 'delta_ocasiao')),
    ('alvo', ('lag_', 'media_movel_')),
    ('calendário', ('nr_ciclo', 'sin_', 'cos_', 'delta_dias')),
    ('empresa', ('crescimento_empresa',)),
]
DESCRICOES = {
    'lag_sazonal_ocasiao': 'Venda no mesmo momento de ocasião do ano anterior (Mães com Mães, Natal com Natal)',
    'lag_sazonal': 'Venda no mesmo número de ciclo do ano anterior',
    'lag_5': 'Venda de 5 ciclos antes',
    'lag_6': 'Venda de 6 ciclos antes',
    'lag_7': 'Venda de 7 ciclos antes',
    'lag_8': 'Venda de 8 ciclos antes',
    'media_movel_3': 'Média da venda dos 3 ciclos que terminam no horizonte',
    'media_movel_6': 'Média da venda dos 6 ciclos que terminam no horizonte',
    'media_movel_12': 'Média da venda dos 12 ciclos que terminam no horizonte',
    'flag_maes': 'Ciclo de Dia das Mães no calendário estratégico',
    'flag_namorados': 'Ciclo de Dia dos Namorados no calendário estratégico',
    'flag_pais': 'Ciclo de Dia dos Pais no calendário estratégico',
    'flag_natal': 'Ciclo de Natal no calendário estratégico',
    'sin_k1': 'Posição do ciclo no ano (seno)',
    'cos_k1': 'Posição do ciclo no ano (cosseno)',
    'sin_k2': 'Posição do ciclo no ano, meio período (seno)',
    'cos_k2': 'Posição do ciclo no ano, meio período (cosseno)',
    'nr_ciclo': 'Número do ciclo no ano',
    'posicao_ocasiao': 'Posição do ciclo dentro da ocasião no calendário estratégico (1 no primeiro ciclo, 0 fora das ocasiões)',
    'delta_desconto_sazonal': 'Desconto médio promocional do ciclo menos o do mesmo momento de ocasião do ano anterior',
    'desconto_medio_promo': 'Desconto médio dos SKUs vendidos em promoção',
    'n_skus_nao_promo': 'SKUs da categoria vendidos fora de promoção (sortimento)',
    'n_skus_desconto_percentual': 'SKUs em promoção de desconto percentual',
    'n_skus_progressivo': 'SKUs em promoção progressiva',
    'n_skus_compre_ganhe': 'SKUs em promoção compre e ganhe',
    'n_skus_compra_casada': 'SKUs em promoção de compra casada',
    'n_skus_combo': 'SKUs vendidos em combo (junção de produtos que não é kit de presente)',
    'crescimento_empresa_6': 'Crescimento recente da venda total da empresa (6 ciclos contra o mesmo período do ano anterior)',
    'ref_plano': 'Referência do plano: soma, nos produtos em promoção no ciclo, da venda média das 3 últimas promoções de cada um até 5 ciclos antes',
    'n_skus_sem_historico': 'Produtos em promoção no ciclo sem promoção anterior conhecida (referência de lançamento)',
    'delta_desconto_ref': 'Desconto do ciclo menos o desconto médio das promoções da referência',
    'delta_progressiva_ref': 'Mecânica progressiva no ciclo menos a parcela com progressiva nas promoções da referência',
    'delta_dias_ref': 'Duração do ciclo menos a duração média dos ciclos da referência',
    'delta_ocasiao_ref': 'Ocasião no ciclo menos a parcela da referência vendida em ocasião',
    'razao_concorrencia_ref': 'Produtos da categoria em promoção no ciclo sobre a média nos ciclos da referência',
    'idade_ref': 'Ciclos desde a última promoção de cada produto',
    'parcela_lancamento_ref': 'Parte da referência do plano que vem da referência de lançamento',
}


def familia_relatorio(feature: str) -> str:
    """Classifica a feature numa família de ``FAMILIAS_RELATORIO`` pelo prefixo do nome."""
    return next((nome for nome, prefixos in FAMILIAS_RELATORIO if feature.startswith(prefixos)), 'outras')


def descricao(feature: str) -> str:
    """Descreve a feature em português; as versões ``_por_cn`` levam "por consultora"."""
    base = feature.removesuffix(SUFIXO_CN)
    texto = DESCRICOES.get(base, base)
    return f'{texto}, por consultora ativa' if feature.endswith(SUFIXO_CN) else texto


def erros(grupo: pd.DataFrame, coluna: str) -> dict:
    """Calcula WAPE e viés de ``coluna`` contra ``y``, com o real no denominador."""
    total = grupo['y'].sum()
    return {
        'wmape': float((grupo['y'] - grupo[coluna]).abs().sum() / total),
        'vies': float((grupo[coluna] - grupo['y']).sum() / total),
    }


def resumo_metricas(linhas: pd.DataFrame, chaves: list[str]) -> list[dict]:
    """Resume modelo e os dois baselines de ``BASELINES_RELATORIO`` por recorte."""
    registros = []
    for valores, grupo in linhas.groupby(chaves, sort=True):
        valores = valores if isinstance(valores, tuple) else (valores,)
        registros.append({
            **{chave: (int(v) if isinstance(v, (int, np.integer)) else v) for chave, v in zip(chaves, valores)},
            'linhas': int(len(grupo)),
            'modelo': erros(grupo, 'previsao'),
            'baseline': erros(grupo, 'baseline'),
            'baseline_cn': erros(grupo, 'baseline_cn'),
        })
    return registros


rotulo_relatorio = next(
    (rotulo for rotulo, run_id in RUNS_IMPORTANCIA.items() if RODADA_RELATORIO in (rotulo, run_id[:len(RODADA_RELATORIO)])),
    None,
)
if len(selecionadas) != 1 or rotulo_relatorio is None:
    print('Relatório: selecione uma única personalidade e mantenha a rodada', RODADA_RELATORIO)
else:
    personalidade = selecionadas[0]
    run_id = RUNS_IMPORTANCIA[rotulo_relatorio]
    run = mlflow.get_run(run_id)
    coluna = run.data.tags['champion']
    params = handle_personality(full_params_obj, personality_key=personalidade)
    hpo = params['modeling']['models_to_run'][0]['models'][0]['hpo_params']
    restricoes = (hpo.get('monotone_constraints') or {}).get('value') or {}

    versao_backtest = int(empilhado.loc[empilhado['rotulo'] == rotulo_relatorio, 'versao_delta'].iloc[0])
    backtest = spark.read.option('versionAsOf', versao_backtest).table(tabela_backtest(personalidade)).toPandas()
    if backtest['unique_id'].nunique() != 1:
        raise ValueError('O relatório é por categoria; a personalidade tem mais de uma série.')
    backtest['lag'] = backtest['ds'] - backtest['cutoff']
    backtest['janela'] = JANELA_ANTERIOR
    for nome, (inicio, fim) in JANELAS.items():
        backtest.loc[backtest['ds'].between(inicio, fim), 'janela'] = nome
    backtest = backtest[backtest['lag'].isin([4, 5])].drop(columns=[c for c in BASELINES_RELATORIO if c in backtest])

    versao_input = int(run.data.tags[f'INPUT_VERSION_{tabela_model_input(personalidade)}'])
    entrada = (
        spark.read.option('versionAsOf', versao_input).table(tabela_model_input(personalidade))
        .select('unique_id', 'ds', *[F.expr(expressao).alias(nome) for nome, expressao in BASELINES_RELATORIO.items()])
        .toPandas()
    )
    todas = backtest.merge(entrada, on=['unique_id', 'ds'], how='left', validate='many_to_one')
    sem_baseline = todas.loc[todas[list(BASELINES_RELATORIO)].isna().any(axis=1), 'cd_ciclo'].unique()
    if len(sem_baseline):
        raise ValueError(f'Baseline nulo nos ciclos {sorted(sem_baseline)}; ajuste BASELINES_RELATORIO.')
    todas['previsao'] = todas[coluna]
    flags = [c for c in todas.columns if c.startswith('flag_')]
    todas['ocasiao'] = 'nenhuma'
    if flags:
        com_ocasiao = todas[flags].max(axis=1).eq(1)
        todas.loc[com_ocasiao, 'ocasiao'] = todas.loc[com_ocasiao, flags].idxmax(axis=1).str.removeprefix('flag_')
    linhas = todas[todas['janela'] != JANELA_ANTERIOR]
    fator = f'fator_vies_{coluna}'

    serie = []
    for ds, ciclo in todas.groupby('ds', sort=True):
        por_lag = ciclo.set_index('lag')
        serie.append({
            'ds': int(ds),
            'cd_ciclo': int(ciclo['cd_ciclo'].iloc[0]),
            'ano': int(ciclo['ano'].iloc[0]),
            'janela': ciclo['janela'].iloc[0],
            'ocasiao': ciclo['ocasiao'].iloc[0],
            'real': float(ciclo['y'].iloc[0]),
            'baseline': float(ciclo['baseline'].iloc[0]),
            'baseline_cn': float(ciclo['baseline_cn'].iloc[0]),
            **{f'previsao_lag{lag}': float(por_lag.loc[lag, 'previsao']) if lag in por_lag.index else None for lag in (4, 5)},
            **{f'fator_lag{lag}': float(por_lag.loc[lag, fator]) if fator in por_lag and lag in por_lag.index else None for lag in (4, 5)},
        })

    importancia_run = carrega_tabela(run_id, 'feature_importance.json')
    features = []
    if importancia_run is not None:
        ganho_total = importancia_run['ganho'].sum()
        for _, linha in importancia_run.sort_values('ganho', ascending=False).iterrows():
            features.append({
                'feature': linha['feature'],
                'familia': familia_relatorio(linha['feature']),
                'descricao': descricao(linha['feature']),
                'ganho': float(linha['ganho'] / ganho_total),
                'cortes': int(linha['cortes']),
                'monotonica': int(restricoes.get(linha['feature'], 0)),
            })

    curva = []
    if rotulo_relatorio in curvas:
        bruta = por_grupo(curvas[rotulo_relatorio])
        bruta['desconto'] = bruta['desconto'].round(2)
        chave = (rotulo_relatorio, linhas['unique_id'].iloc[0])
        for grupo in GRUPOS_CURVA:
            parte = bruta[bruta['grupo'] == grupo]
            if parte.empty:
                continue
            pontos = resposta[(resposta['rodada'] == rotulo_relatorio) & (resposta['grupo'] == grupo)]
            realizado = parte.drop_duplicates('ds')
            curva.append({
                'grupo': grupo,
                'ciclos': int(realizado['ds'].nunique()),
                'desconto_real': float(desconto_real[(*chave, grupo)]),
                'suporte_min': float(limites.loc[(*chave, grupo), 'suporte_min']) if tem_suporte else None,
                'suporte_max': float(limites.loc[(*chave, grupo), 'suporte_max']) if tem_suporte else None,
                'crescentes': float(crescentes[(*chave, grupo)]),
                'previsao_media_ciclo': float(realizado['previsao_real'].mean()),
                'pontos': [
                    {'desconto': float(p['desconto']), 'volume_relativo': float(p['volume_relativo'])}
                    for _, p in pontos.sort_values('desconto').iterrows()
                ],
            })

    fator_final = carrega_tabela(run_id, 'fator_vies.json')
    dados = {
        'meta': {
            'personalidade': personalidade,
            'categoria': str(linhas['categoria'].iloc[0]) if 'categoria' in linhas else str(linhas['unique_id'].iloc[0]),
            'run_id': run_id,
            'data_run': pd.Timestamp(run.info.start_time, unit='ms').strftime('%Y-%m-%d'),
            'descricao': run.data.tags.get('experiment_description', ''),
            'modelo': coluna,
            'versao_backtest': versao_backtest,
            'versao_input': versao_input,
            'fator_vies_final': None if fator_final is None else float(fator_final['fator'].iloc[0]),
            'janelas': {nome: [int(inicio), None if fim == float('inf') else int(fim)] for nome, (inicio, fim) in JANELAS.items()},
            'baselines': BASELINES_RELATORIO,
        },
        'metricas': {
            'por_ano': resumo_metricas(linhas, ['ano', 'janela']),
            'por_lag': resumo_metricas(linhas, ['ano', 'janela', 'lag']),
        },
        'serie': serie,
        'features': features,
        'hiperparametros': {k: v for k, v in run.data.params.items() if k not in {'n_jobs', 'verbosity', 'random_state'}},
        'curva': curva,
        'textos': {},
    }
    os.makedirs(PASTA_RELATORIOS, exist_ok=True)
    caminho = os.path.join(PASTA_RELATORIOS, f'{personalidade}.json')
    with open(caminho, 'w', encoding='utf-8') as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=1)
    display(pd.DataFrame([
        {'janela': m['janela'], 'ano': m['ano'], 'linhas': m['linhas'],
         'WAPE': m['modelo']['wmape'], 'Viés': m['modelo']['vies'],
         **{BASELINES_RELATORIO[b]: m[b]['wmape'] for b in BASELINES_RELATORIO}}
        for m in dados['metricas']['por_ano']
    ]).style.format('{:.1%}', subset=['WAPE', 'Viés', *BASELINES_RELATORIO.values()])
      .set_caption(f'Relatório gravado em {caminho}').set_table_styles(ESTILOS_TABELA))
