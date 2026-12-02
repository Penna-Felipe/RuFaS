import streamlit as st

import pandas as pd

from interface.componentes.graficos import (
    grafico_comparativo,
)

from interface.telas.dietas import (
    exibir_dietas,
)

from interface.telas.nutricao import (
    exibir_nutricao,
)

from interface.telas.desempenho import (
    exibir_desempenho,
)

def exibir_indicadores(
    resumo: pd.DataFrame
) -> None:
    """
    Apresenta os indicadores agrupados por otimizador.
    """

    dados = resumo.set_index("indicador")

    custo_highs = dados.loc["custo_total", "highs"]
    custo_slsqp = dados.loc["custo_total", "slsqp"]

    leite_highs = dados.loc["leite_total_kg", "highs"]
    leite_slsqp = dados.loc["leite_total_kg", "slsqp"]

    diferenca = dados.loc[
        "custo_total", "diferenca_percentual"
    ]

    # Indicadores do HiGHS.
    with st.container(border=True):

        st.markdown(
            "### :blue[HiGHS] — Programação linear iterativa"
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Custo total de alimentação",
            f"{custo_highs:,.2f}",
            delta=f"{diferenca:.4f}%",
            delta_color="inverse",
        )

        col2.metric(
            "Produção total de leite",
            f"{leite_highs:,.2f} kg",
        )

    # Indicadores do SLSQP.
    with st.container(border=True):

        st.markdown(
            "### :orange[SLSQP] — Programação não linear"
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Custo total de alimentação",
            f"{custo_slsqp:,.2f}",
        )

        col2.metric(
            "Produção total de leite",
            f"{leite_slsqp:,.2f} kg",
        )

def exibir_graficos_gerais(
    resultados_diarios: pd.DataFrame
) -> None:
    """
    Apresenta os gráficos gerais da simulação.
    """

    dados = resultados_diarios.copy()

    dados = dados.sort_values("dia")

    # Apresenta os dias começando em 1,
    # sem alterar os dados originais do RuFaS.
    dados["dia_exibicao"] = dados["dia"] + 1

    # Gráfico de produção diária de leite.
    figura_leite = grafico_comparativo(
        dataframe=dados,
        coluna_x="dia_exibicao",
        coluna_highs="leite_kg_highs",
        coluna_slsqp="leite_kg_slsqp",
        titulo="Produção diária de leite",
        titulo_x="Dia da simulação",
        titulo_y="Produção de leite (kg)",
    )

    # Gráfico de custo diário.
    figura_custo = grafico_comparativo(
        dataframe=dados,
        coluna_x="dia_exibicao",
        coluna_highs="custo_rebanho_highs",
        coluna_slsqp="custo_rebanho_slsqp",
        titulo="Custo diário de alimentação",
        titulo_x="Dia da simulação",
        titulo_y="Custo diário",
    )

    col1, col2 = st.columns(2)

    with col1:
        st.plotly_chart(
            figura_leite,
            use_container_width=True,
        )

    with col2:
        st.plotly_chart(
            figura_custo,
            use_container_width=True,
        )

    # Calcula o custo acumulado ao longo dos dias.
    dados["custo_acumulado_highs"] = (
        dados["custo_rebanho_highs"].cumsum()
    )

    dados["custo_acumulado_slsqp"] = (
        dados["custo_rebanho_slsqp"].cumsum()
    )

    figura_acumulado = grafico_comparativo(
        dataframe=dados,
        coluna_x="dia_exibicao",
        coluna_highs="custo_acumulado_highs",
        coluna_slsqp="custo_acumulado_slsqp",
        titulo="Custo acumulado de alimentação",
        titulo_x="Dia da simulação",
        titulo_y="Custo acumulado",
    )

    st.plotly_chart(
        figura_acumulado,
        use_container_width=True,
    )

def exibir_resultados():

    st.title("Resultados da simulação")

    comparacoes = st.session_state["comparacoes"]

    if comparacoes is None:

        st.warning(
            "Nenhuma simulação foi executada."
        )

        return

    dias = st.session_state["dias_simulados"]

    st.caption(
        f"Período simulado: {dias} dias | NRC"
    )

    # Separa os resultados em abas.
    geral, dietas, nutricao, desempenho = st.tabs([
        "Visão geral",
        "Dietas",
        "Nutrição",
        "Desempenho",
    ])

    with geral:

        exibir_indicadores(
            comparacoes["resumos"]
        )

        st.divider()

        exibir_graficos_gerais(
            comparacoes["resultados_diarios"]
        )

    with st.expander(
        "Visualizar tabela comparativa completa"
    ):

        st.dataframe(
            comparacoes["resumos"],
            hide_index=True,
        )

    with dietas:

        exibir_dietas(
            comparacoes["dietas"]
        )

    with nutricao:

        exibir_nutricao(
            comparacoes["balanco"],
            comparacoes["validacao"],
        )

    with desempenho:

        exibir_desempenho(
            comparacoes,
            st.session_state["resultados"],
        )