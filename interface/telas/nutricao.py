import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from interface.telas.dietas import CATEGORIAS

from interface.componentes.graficos import (
    COR_HIGHS,
    COR_SLSQP,
    grafico_comparativo,
    aplicar_estilo_padrao,
)

NUTRIENTES = {
    "materia_seca": "Matéria seca",
    "proteina_metabolizavel": "Proteína metabolizável",
    "calcio": "Cálcio",
    "fosforo": "Fósforo",
    "energia_manutencao_atividade": (
        "Energia de manutenção e atividade"
    ),
    "energia_crescimento": "Energia de crescimento",
    "energia_lactacao_gestacao": (
        "Energia de lactação e gestação"
    ),
}

def grafico_balanco_nutricional(
    dados: pd.Series
) -> go.Figure:
    """
    Compara as exigências e ofertas nutricionais
    dos dois otimizadores.
    """

    figura = go.Figure()

    # Exigências nutricionais de cada simulação.
    figura.add_trace(
        go.Bar(
            x=["HiGHS", "SLSQP"],
            y=[
                dados["exigencia_highs"],
                dados["exigencia_slsqp"],
            ],
            name="Exigência",
            marker_color="#94a3b8",
        )
    )

    # Ofertas nutricionais de cada método.
    figura.add_trace(
        go.Bar(
            x=["HiGHS", "SLSQP"],
            y=[
                dados["oferta_highs"],
                dados["oferta_slsqp"],
            ],
            name="Oferta",
            marker_color=[
                COR_HIGHS,
                COR_SLSQP,
            ],
        )
    )

    figura.update_layout(
        title="Exigência x oferta nutricional",
        yaxis_title=dados["unidade"],
        barmode="group",
        height=400,
        hovermode="x unified",
        legend=dict(
            orientation="h",
            y=1.12,
        ),
    )

    return aplicar_estilo_padrao(figura)

def exibir_nutricao(
    balanco: pd.DataFrame,
    validacao: pd.DataFrame,
) -> None:
    """
    Apresenta os resultados nutricionais por
    dia, baia e nutriente.
    """

    st.subheader("Balanço nutricional")

    if balanco.empty:
        st.warning(
            "Nenhum balanço nutricional disponível."
        )
        return

    # Identifica os dias disponíveis.
    dias = sorted(balanco["dia"].unique())

    col1, col2, col3 = st.columns(3)

    with col1:

        dia = st.selectbox(
            "Dia da simulação",
            options=dias,
            format_func=lambda v: f"Dia {v + 1}",
            key="nutricao_dia",
        )

    dados_dia = balanco[
        balanco["dia"] == dia
    ].copy()

    # Identifica as baias disponíveis.
    baias = (
        dados_dia[["id_baia", "categoria"]]
        .drop_duplicates()
        .sort_values("id_baia")
    )

    opcoes_baias = {
        (linha.id_baia, linha.categoria): (
            f"Baia {linha.id_baia} — "
            f"{CATEGORIAS.get(linha.categoria, linha.categoria)}"
        )
        for linha in baias.itertuples(index=False)
    }

    with col2:

        baia = st.selectbox(
            "Baia / categoria animal",
            options=list(opcoes_baias),
            format_func=lambda v: opcoes_baias[v],
            key="nutricao_baia",
        )

    # Filtra a baia selecionada.
    dados_baia = dados_dia[
        (dados_dia["id_baia"] == baia[0])
        & (dados_dia["categoria"] == baia[1])
    ].copy()

    nutrientes = dados_baia["nutriente"].unique()

    with col3:

        nutriente = st.selectbox(
            "Nutriente",
            options=nutrientes,
            format_func=lambda v: NUTRIENTES.get(v, v),
            key="nutricao_nutriente",
        )

    # Recupera o balanço do nutriente selecionado.
    dados = dados_baia[
        dados_baia["nutriente"] == nutriente
    ].iloc[0]

    unidade = dados["unidade"]

    st.divider()

    # Indicadores nutricionais de cada método.
    for metodo, nome, cor in [
        ("highs", "HiGHS", "blue"),
        ("slsqp", "SLSQP", "orange"),
    ]:

        with st.container(border=True):

            st.markdown(f"### :{cor}[{nome}]")

            col1, col2, col3 = st.columns(3)

            exigencia = dados[f"exigencia_{metodo}"]
            oferta = dados[f"oferta_{metodo}"]

            diferenca = oferta - exigencia

            col1.metric(
                "Exigência nutricional",
                f"{exigencia:.4f} {unidade}",
            )

            col2.metric(
                "Oferta nutricional",
                f"{oferta:.4f} {unidade}",
            )

            col3.metric(
                "Oferta menos exigência",
                f"{diferenca:.4f} {unidade}",
            )

    # Apresenta o gráfico nutricional.
    figura = grafico_balanco_nutricional(dados)

    st.plotly_chart(
        figura,
        use_container_width=True,
    )

    # Apresenta a validação original do RuFaS.
    st.subheader("Validação nutricional da dieta")

    validacao_baia = validacao[
        (validacao["dia"] == dia)
        & (validacao["id_baia"] == baia[0])
        & (validacao["categoria"] == baia[1])
    ]

    for metodo, nome in [
        ("highs", "HiGHS"),
        ("slsqp", "SLSQP"),
    ]:

        if validacao_baia.empty:

            st.warning(
                f"{nome}: validação indisponível."
            )

        elif validacao_baia[
            f"dieta_aprovada_{metodo}"
        ].iloc[0]:

            st.success(f"{nome}: dieta aprovada.")

        else:

            st.error(f"{nome}: dieta reprovada.")

    with st.expander("Visualizar balanço detalhado"):

        st.dataframe(
            dados_baia,
            hide_index=True,
        )