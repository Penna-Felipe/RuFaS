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

from interface.telas.resultados_individuais import (
    METODOS,
    exibir_visao_geral_individual,
    exibir_dietas_individuais,
    exibir_nutricao_individual,
    exibir_desempenho_individual,
)

from interface.telas.simulacao import (
    exibir_estados_simulacao,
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

def exibir_resultados_comparativos(
    comparacoes: dict,
    resultados: dict,
) -> None:
    """
    Apresenta a comparação entre os otimizadores
    considerando somente os dias em comum.
    """

    dias_comparados = st.session_state["dias_simulados"]

    dias_solicitados = st.session_state["dias_solicitados"]

    st.caption(
        f"Período comparado: {dias_comparados} "
        f"de {dias_solicitados} dias | NRC"
    )

    if dias_comparados < dias_solicitados:

        st.warning(
            "Comparação parcial. Os indicadores "
            "consideram somente os dias em comum."
        )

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
            resultados,
        )

def exibir_resultado_individual(
    resultado: dict,
    metodo: str,
) -> None:
    """
    Organiza as abas de visualização dos
    resultados de um único otimizador.
    """

    simulacao = resultado["simulacao"]

    configuracao = METODOS[metodo]

    nome = configuracao["nome"]

    cor = configuracao["cor_streamlit"]

    st.subheader(
        f"Resultados individuais — :{cor}[{nome}]"
    )

    if simulacao is None:

        st.warning(
            "Nenhum resultado disponível "
            "para este otimizador."
        )

        return

    dias_obtidos = resultado["dias_obtidos"]

    dias_solicitados = resultado["dias_solicitados"]

    st.caption(
        f"Período disponível: {dias_obtidos} "
        f"de {dias_solicitados} dias | NRC"
    )

    # Informa quando a simulação é parcial.
    if resultado["estado"] == "parcial":

        st.warning(
            "Simulação parcial. Os indicadores "
            "consideram somente os resultados disponíveis."
        )

    geral, dietas, nutricao, desempenho = st.tabs([
        "Visão geral",
        "Dietas",
        "Nutrição",
        "Desempenho",
    ])

    with geral:

        exibir_visao_geral_individual(
            simulacao,
            metodo,
        )

    with dietas:

        exibir_dietas_individuais(
            simulacao,
            metodo,
        )

    with nutricao:

        exibir_nutricao_individual(
            simulacao,
            metodo,
        )

    with desempenho:

        exibir_desempenho_individual(
            simulacao,
            resultado,
            metodo,
        )

def exibir_resultados() -> None:
    """
    Controla a apresentação dos resultados
    comparativos e individuais das simulações.
    """

    st.title("Resultados da simulação")

    resultados = st.session_state.get(
        "resultados"
    )

    comparacoes = st.session_state.get(
        "comparacoes"
    )

    # Verifica se existe uma execução anterior.
    if resultados is None:

        st.warning(
            "Nenhuma simulação foi executada."
        )

        return

    # Apresenta os estados individuais.
    with st.expander(
        "Estado das simulações",
        expanded=False,
    ):

        exibir_estados_simulacao(resultados)

    # Define os modos de visualização disponíveis.
    opcoes = {}

    if comparacoes is not None:

        opcoes["comparacao"] = "Comparação"

    # Adiciona os métodos com resultados válidos.
    for metodo in ["highs", "slsqp"]:

        resultado = resultados[metodo]

        if (
            resultado["estado"] in (
                "concluida",
                "parcial",
            )
            and resultado["simulacao"] is not None
        ):

            opcoes[metodo] = METODOS[metodo]["nome"]

    # Informa quando não existe comparação.
    if comparacoes is None:

        st.warning(
            "Comparação entre os métodos indisponível."
        )

        erro = st.session_state.get(
            "erro_comparacao"
        )

        if erro:

            st.caption(erro)

    # Verifica se existe algum resultado visualizável.
    if not opcoes:

        st.error(
            "Nenhum dos métodos retornou "
            "resultados válidos para análise."
        )

        return

    # Seleciona o modo de visualização.
    modo = st.radio(
        "Modo de visualização",
        options=list(opcoes),
        format_func=lambda valor: opcoes[valor],
        horizontal=True,
        key="modo_visualizacao_resultados",
    )

    st.divider()

    # Direciona para a visualização selecionada.
    if modo == "comparacao":

        exibir_resultados_comparativos(
            comparacoes,
            resultados,
        )

    else:

        exibir_resultado_individual(
            resultados[modo],
            modo,
        )