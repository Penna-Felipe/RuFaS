import pandas as pd
import streamlit as st

from interface.componentes.graficos import (
    grafico_barras_horizontal,
)

from interface.servicos.alimentos import (
    carregar_nomes_alimentos,
)

# Tradução das categorias animais.
CATEGORIAS = {
    "CALF": "Bezerros",
    "GROWING": "Crescimento",
    "CLOSE_UP": "Pré-parto",
    "GROWING_AND_CLOSE_UP": "Crescimento e pré-parto",
    "LAC_COW": "Vacas em lactação",
}

def exibir_dietas(
    dietas: pd.DataFrame
) -> None:
    """
    Apresenta as dietas recomendadas pelos dois
    otimizadores, com filtros por dia e baia.
    """

    st.subheader("Composição das dietas")

    if dietas.empty:
        st.warning("Nenhuma dieta disponível.")
        return

    # Identifica os dias disponíveis.
    dias = sorted(dietas["dia"].unique())

    col1, col2 = st.columns(2)

    with col1:

        dia = st.selectbox(
            "Dia da simulação",
            options=dias,
            format_func=lambda valor: f"Dia {valor + 1}",
        )

    # Filtra as dietas do dia selecionado.
    dados_dia = dietas[
        dietas["dia"] == dia
    ].copy()

    # Identifica as baias disponíveis naquele dia.
    baias = (
        dados_dia[["id_baia", "categoria"]]
        .drop_duplicates()
        .sort_values("id_baia")
    )

    opcoes_baias = {
        (linha.id_baia, linha.categoria):
        (
            f"Baia {linha.id_baia} — "
            f"{CATEGORIAS.get(linha.categoria, linha.categoria)}"
        )
        for linha in baias.itertuples(index=False)
    }

    with col2:

        baia = st.selectbox(
            "Baia / categoria animal",
            options=list(opcoes_baias),
            format_func=lambda valor: opcoes_baias[valor],
        )

    # Filtra a dieta da baia selecionada.
    dados = dados_dia[
        (dados_dia["id_baia"] == baia[0])
        & (dados_dia["categoria"] == baia[1])
    ].copy()

    # Carrega os nomes originais dos alimentos.
    nomes_alimentos = carregar_nomes_alimentos()

    # Relaciona cada ID ao nome correspondente.
    dados["ingrediente"] = (
        dados["id_alimento"]
        .map(nomes_alimentos)
    )

    # Mantém o ID como identificação alternativa
    # caso algum alimento não esteja na biblioteca.
    dados["ingrediente"] = (
        dados["ingrediente"].fillna(
            "Ingrediente "
            + dados["id_alimento"].astype(str)
        )
    )

    # Indicadores de matéria seca.
    ms_highs = dados["kg_ms_animal_highs"].sum()
    ms_slsqp = dados["kg_ms_animal_slsqp"].sum()

    col1, col2 = st.columns(2)

    col1.metric(
        "Matéria seca — HiGHS",
        f"{ms_highs:.4f} kg/animal",
    )

    col2.metric(
        "Matéria seca — SLSQP",
        f"{ms_slsqp:.4f} kg/animal",
    )

    st.divider()

    # Gráfico da composição da dieta.
    figura = grafico_barras_horizontal(
        dataframe=dados,
        coluna_categoria="ingrediente",
        coluna_highs="kg_ms_animal_highs",
        coluna_slsqp="kg_ms_animal_slsqp",
        titulo="Composição da dieta por animal",
        titulo_x="kg de matéria seca / animal / dia",
        titulo_y="Ingrediente",
    )

    st.plotly_chart(
        figura,
        use_container_width=True,
    )

    # Gráfico dos custos por ingrediente.
    figura_custos = grafico_barras_horizontal(
        dataframe=dados,
        coluna_categoria="ingrediente",
        coluna_highs="custo_animal_highs",
        coluna_slsqp="custo_animal_slsqp",
        titulo="Custo por ingrediente",
        titulo_x="Custo / animal / dia",
        titulo_y="Ingrediente",
    )

    st.plotly_chart(
        figura_custos,
        use_container_width=True,
    )

    # Disponibiliza os dados detalhados.
    with st.expander("Visualizar composição detalhada"):

        st.dataframe(
            dados,
            hide_index=True,
        )