"""Gera a página HTML única do relatório das categorias a partir dos JSON exportados.

Lê os JSON gravados pela seção "Relatório da categoria" do
``explore/compara_rodadas.ipynb`` (um por categoria), confere as chaves que a
página usa, completa as métricas a partir da série do backtest (WAPE Natura por
ano e por lag e as métricas do campeão em todas as janelas) e injeta todos em
``assets/relatorio.template.html``, com o título, os textos da visão geral e da
metodologia e os nomes dos baselines do JSON de página (``assets/pagina_*.json``,
um por base). A página abre na visão geral e tem uma aba por categoria, na ordem
dos arquivos.

Examples
--------
>>> python scripts/gera_pagina.py explore/relatorios/cat_perfumaria.json explore/relatorios/cat_presentes.json --saida explore/relatorios/forecast_categorias.html
>>> python scripts/gera_pagina.py explore/relatorios/transvd/cat_perfumaria.json --pagina assets/pagina_transvd.json --saida explore/relatorios/forecast_categorias_transvd.html
"""

import argparse
import json
import math
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TEMPLATE = ASSETS / "relatorio.template.html"
PAGINA_PADRAO = ASSETS / "pagina_base_antiga.json"
CHAVES_PAGINA = ["titulo", "rotulo_topo", "visao_geral", "metodo_intro", "metodo_figura", "metodo", "baselines"]
CHAVES = {
    "meta": ["personalidade", "categoria", "run_id", "data_run", "modelo"],
    "metricas": ["por_ano", "por_lag"],
}
CHAVES_SERIE = ["ds", "cd_ciclo", "ano", "janela", "ocasiao", "real", "baseline", "baseline_cn", "previsao_lag4", "previsao_lag5"]
TEXTOS = ["resumo", "metricas", "serie", "features"]
LAGS = (4, 5)
COLUNAS = {"modelo": "previsao", "baseline": "baseline", "baseline_cn": "baseline_cn"}
TOLERANCIA = 1e-6


def valida(dados: dict) -> list[str]:
    """Lista os problemas que impedem a página de renderizar; vazia quando o JSON está completo."""
    problemas = []
    for bloco, chaves in CHAVES.items():
        if bloco not in dados:
            problemas.append(f"falta o bloco '{bloco}'")
            continue
        problemas += [f"falta '{bloco}.{c}'" for c in chaves if c not in dados[bloco]]
    for bloco in ("serie", "features"):
        if not dados.get(bloco):
            problemas.append(f"'{bloco}' está vazio")
    if dados.get("serie"):
        faltam = [c for c in CHAVES_SERIE if c not in dados["serie"][0]]
        problemas += [f"falta 'serie[].{c}'" for c in faltam]
    if "hiperparametros" not in dados:
        problemas.append("falta o bloco 'hiperparametros'")
    return problemas


def linhas_backtest(serie: list[dict]) -> list[dict]:
    """Desdobra a série em uma linha por ciclo e lag com previsão.

    Parameters
    ----------
    serie : list of dict
        ``dados['serie']``, um item por ciclo com ``previsao_lag4`` e ``previsao_lag5``.

    Returns
    -------
    list of dict
        ``ano``, ``lag``, ``real``, ``previsao``, ``baseline`` e ``baseline_cn`` de cada
        ciclo × lag com previsão, as mesmas linhas das métricas do ``compara_rodadas``.
    """
    return [
        {
            "ano": ciclo["ano"],
            "lag": lag,
            "real": ciclo["real"],
            "previsao": ciclo[f"previsao_lag{lag}"],
            "baseline": ciclo["baseline"],
            "baseline_cn": ciclo["baseline_cn"],
        }
        for ciclo in serie
        for lag in LAGS
        if ciclo.get(f"previsao_lag{lag}") is not None
    ]


def erros(linhas: list[dict], coluna: str, completo: bool = False) -> dict:
    """Calcula WAPE, WAPE Natura e viés de ``coluna`` contra o real, com o real no denominador.

    Parameters
    ----------
    linhas : list of dict
        Linhas de ``linhas_backtest``.
    coluna : str
        ``previsao``, ``baseline`` ou ``baseline_cn``.
    completo : bool, default False
        Inclui MAE e RMSE, como nas métricas ``champ_*`` do ``03``.

    Returns
    -------
    dict
        ``wmape``, ``wape_natura`` (``Σ y·|y − ŷ| / ŷ ÷ Σ y``, a fórmula do D-30; linhas
        com previsão não positiva ficam de fora) e ``vies``; com ``completo``, também
        ``mae`` e ``rmse``.
    """
    real = sum(linha["real"] for linha in linhas)
    absolutos = [abs(linha["real"] - linha[coluna]) for linha in linhas]
    resultado = {
        "wmape": sum(absolutos) / real,
        "wape_natura": sum(linha["real"] * erro / linha[coluna] for linha, erro in zip(linhas, absolutos) if linha[coluna] > 0) / real,
        "vies": sum(linha[coluna] - linha["real"] for linha in linhas) / real,
    }
    if completo:
        resultado["mae"] = sum(absolutos) / len(linhas)
        resultado["rmse"] = math.sqrt(sum(erro**2 for erro in absolutos) / len(linhas))
    return resultado


def completa_metricas(dados: dict) -> list[str]:
    """Acrescenta às métricas do JSON o WAPE Natura e o recorte de todas as janelas.

    Recalcula, a partir de ``serie``, o WAPE Natura do modelo e dos baselines em cada
    item de ``metricas.por_ano`` e ``metricas.por_lag``, e grava ``metricas.todas``
    (todas as linhas da série nos lags 4 e 5, inclusive as da janela ``anterior``:
    o recorte das métricas ``champ_*`` do ``03``, com MAE e RMSE do modelo).

    Parameters
    ----------
    dados : dict
        JSON da categoria, alterado no lugar.

    Returns
    -------
    list of str
        Divergências entre o WAPE e o viés por ano recalculados e os do JSON; vazia
        quando a série reproduz as métricas exportadas.
    """
    linhas = linhas_backtest(dados["serie"])
    divergencias = []
    for chave in ("por_ano", "por_lag"):
        for item in dados["metricas"][chave]:
            recorte = [l for l in linhas if l["ano"] == item["ano"] and ("lag" not in item or l["lag"] == item["lag"])]
            for nome, coluna in COLUNAS.items():
                calculado = erros(recorte, coluna)
                for metrica in ("wmape", "vies"):
                    if abs(calculado[metrica] - item[nome][metrica]) > TOLERANCIA:
                        divergencias.append(f"{chave} {item['ano']} lag {item.get('lag', '4 e 5')} {nome}.{metrica}")
                item[nome]["wape_natura"] = calculado["wape_natura"]
    dados["metricas"]["todas"] = {
        "linhas": len(linhas),
        "modelo": erros(linhas, "previsao", completo=True),
        "baseline": erros(linhas, "baseline"),
        "baseline_cn": erros(linhas, "baseline_cn"),
    }
    return divergencias


def main() -> int:
    """Valida os JSON, injeta no template e grava o HTML."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dados", type=Path, nargs="+", help="JSON exportados pelo compara_rodadas, um por categoria, na ordem das abas")
    parser.add_argument("--pagina", type=Path, default=PAGINA_PADRAO, help="JSON com título, textos da visão geral e da metodologia e nomes dos baselines")
    parser.add_argument("--saida", type=Path, required=True, help="HTML a gravar")
    args = parser.parse_args()

    pagina = json.loads(args.pagina.read_text(encoding="utf-8"))
    faltam = [c for c in CHAVES_PAGINA if c not in pagina]
    if faltam:
        print(f"{args.pagina.name}: falta {', '.join(faltam)}", file=sys.stderr)
        return 1

    categorias = []
    for caminho in args.dados:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        problemas = valida(dados)
        if problemas:
            print(f"{caminho.name}: JSON incompleto:\n- " + "\n- ".join(problemas), file=sys.stderr)
            return 1
        divergencias = completa_metricas(dados)
        if divergencias:
            print(f"{caminho.name}: a série não reproduz as métricas exportadas:\n- " + "\n- ".join(divergencias), file=sys.stderr)
            return 1
        textos = TEXTOS + (["desconto"] if dados.get("curva") else [])
        sem_texto = [t for t in textos if not dados.get("textos", {}).get(t)]
        if sem_texto:
            print(f"Aviso ({caminho.name}): textos sem leitura própria (a página usa o texto padrão): {', '.join(sem_texto)}", file=sys.stderr)
        if not dados.get("curva"):
            print(f"Aviso ({caminho.name}): sem curva de desconto; a seção fica oculta", file=sys.stderr)
        categorias.append(dados)
    personalidades = [d["meta"]["personalidade"] for d in categorias]
    repetidas = sorted({p for p in personalidades if personalidades.count(p) > 1})
    if repetidas:
        print(f"Personalidade repetida: {', '.join(repetidas)}", file=sys.stderr)
        return 1

    conteudo = json.dumps({"categorias": categorias}, ensure_ascii=False).replace("</", "<\\/")
    html = (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("__TITULO__", pagina["titulo"])
        .replace("__PAGINA__", json.dumps(pagina, ensure_ascii=False).replace("</", "<\\/"))
        .replace("__DADOS__", conteudo)
    )
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(html, encoding="utf-8")
    print(f"Página gravada em {args.saida} ({len(html) / 1024:.0f} KB, {len(categorias)} categorias)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
