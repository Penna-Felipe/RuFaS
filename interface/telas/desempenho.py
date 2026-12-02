import pandas as pd
import streamlit as st

from interface.telas.dietas import CATEGORIAS

from interface.componentes.graficos import (
    grafico_comparativo,
    grafico_barras_comparativo,
)

def exibir_indicadores_computacionais(
    resumo: pd.DataFrame,
    resultados: dict,
) -> None:
    """
    Apresenta os indicadores de desempenho
    computacional de cada otimizador.
    """

    dados = resumo.set_index("indicador")

    for metodo, nome, cor in [
        ("highs", "HiGHS", "blue"),
        ("slsqp", "SLSQP", "orange"),
    ]:

        tempo_simulacao = resultados[metodo][
            "execucao"
        ]["tempo_total"]

        tempo_otimizacao = dados.loc[
            "tempo_otimizacao_s", metodo
        ]

        tempo_medio = dados.loc[
            "tempo_medio_tentativa_ms", metodo
        ]

        taxa_sucesso = dados.loc[
            "taxa_sucesso_tentativas", metodo
        ]

        with st.container(border=True):

            st.markdown(f"### :{cor}[{nome}]")

            col1, col2 = st.columns(2)

            col1.metric(
                "Tempo total da simulação",
                f"{tempo_simulacao:.4f} s",
            )

            col2.metric(
                "Tempo exclusivo da otimização",
                f"{tempo_otimizacao:.4f} s",
            )

            col3, col4 = st.columns(2)

            col3.metric(
                "Tempo médio por tentativa",
                f"{tempo_medio:.4f} ms",
            )

            col4.metric(
                "Taxa de sucesso",
                f"{taxa_sucesso:.2f}%",
            )
def exibir_graficos_computacionais(
    desempenho_baias: pd.DataFrame,
    resultados: dict,
) -> None:
    """
    Apresenta o desempenho por baia e por
    dia da simulação.
    """

    dados = desempenho_baias.copy()

    # Identifica cada baia.
    dados["nome_baia"] = dados.apply(
        lambda linha: (
            f"Baia {linha['id_baia']} - "
            f"{CATEGORIAS.get(linha['categoria'], linha['categoria'])}"
        ),
        axis=1,
    )

    # Converte os tempos de segundos para milissegundos.
    dados["tempo_highs_ms"] = (
        dados["tempo_otimizacao_s_highs"] * 1000
    )

    dados["tempo_slsqp_ms"] = (
        dados["tempo_otimizacao_s_slsqp"] * 1000
    )

    figura_baias = grafico_barras_comparativo(
        dataframe=dados,
        coluna_x="nome_baia",
        coluna_highs="tempo_highs_ms",
        coluna_slsqp="tempo_slsqp_ms",
        titulo="Tempo acumulado de otimização por baia",
        titulo_x="Baia",
        titulo_y="Tempo (ms)",
    )

    st.plotly_chart(
        figura_baias,
        use_container_width=True,
    )

    # Recupera as métricas individuais.
    highs = resultados["highs"]["simulacao"][
        "metricas_otimizacao"
    ]

    slsqp = resultados["slsqp"]["simulacao"][
        "metricas_otimizacao"
    ]

    # Soma todas as tentativas realizadas em cada dia.
    diario_highs = (
        highs.groupby("dia")["tempo_otimizacao"]
        .sum()
        .rename("highs")
    )

    diario_slsqp = (
        slsqp.groupby("dia")["tempo_otimizacao"]
        .sum()
        .rename("slsqp")
    )

    diario = pd.concat(
        [diario_highs, diario_slsqp],
        axis=1,
    ).reset_index()

    diario = diario.sort_values("dia")

    diario["dia_exibicao"] = diario["dia"] + 1

    diario["highs"] *= 1000
    diario["slsqp"] *= 1000

    figura_diaria = grafico_comparativo(
        dataframe=diario,
        coluna_x="dia_exibicao",
        coluna_highs="highs",
        coluna_slsqp="slsqp",
        titulo="Tempo diário de otimização",
        titulo_x="Dia da simulação",
        titulo_y="Tempo (ms)",
    )

    st.plotly_chart(
        figura_diaria,
        use_container_width=True,
    )

def exibir_desempenho(
    comparacoes: dict,
    resultados: dict,
) -> None:
    """
    Apresenta a análise de desempenho computacional.
    """

    st.subheader("Desempenho computacional")

    exibir_indicadores_computacionais(
        comparacoes["resumos"],
        resultados,
    )

    st.divider()

    # Recupera os tempos totais.
    tempo_highs = resultados["highs"][
        "execucao"
    ]["tempo_total"]

    tempo_slsqp = resultados["slsqp"][
        "execucao"
    ]["tempo_total"]

    dados = comparacoes["resumos"].set_index(
        "indicador"
    )

    otimizacao_highs = dados.loc[
        "tempo_otimizacao_s", "highs"
    ]

    otimizacao_slsqp = dados.loc[
        "tempo_otimizacao_s", "slsqp"
    ]

    # Calcula os speedups.
    speedup_simulacao = (
        tempo_slsqp / tempo_highs
    )

    speedup_otimizacao = (
        otimizacao_slsqp / otimizacao_highs
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Speedup da simulação",
        f"{speedup_simulacao:.4f}x",
    )

    col2.metric(
        "Speedup da otimização",
        f"{speedup_otimizacao:.4f}x",
    )

    st.caption(
        "Speedup superior a 1 indica menor tempo "
        "computacional do HiGHS."
    )

    st.divider()

    exibir_graficos_computacionais(
        comparacoes["desempenho_baias"],
        resultados,
    )

    with st.expander(
        "Visualizar métricas computacionais detalhadas"
    ):

        st.dataframe(
            comparacoes["desempenho_baias"],
            hide_index=True,
        )

    st.caption(
        "Os tempos computacionais podem variar conforme "
        "o ambiente de execução e a complexidade do cenário. "
        "A versão experimental ainda inclui diagnósticos "
        "adicionais no otimizador linear."
    )