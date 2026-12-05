import pandas as pd
import streamlit as st

from interface.componentes.graficos import (
    grafico_barras_horizontal,
    grafico_rosca,
    gerar_cores_categorias,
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

    # Calcula a quantidade total de matéria seca.
    ms_highs = dados["kg_ms_animal_highs"].sum()
    ms_slsqp = dados["kg_ms_animal_slsqp"].sum()

    # Calcula o custo diário por animal.
    custo_highs = dados["custo_animal_highs"].sum()
    custo_slsqp = dados["custo_animal_slsqp"].sum()

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            st.markdown("### :blue[HiGHS]")

            st.metric(
                "Matéria seca",
                f"{ms_highs:.4f} kg/animal/dia",
            )

            st.metric(
                "Custo diário por animal",
                f"{custo_highs:.4f}",
            )

    with col2:

        with st.container(border=True):

            st.markdown("### :orange[SLSQP]")

            st.metric(
                "Matéria seca",
                f"{ms_slsqp:.4f} kg/animal/dia",
            )

            st.metric(
                "Custo diário por animal",
                f"{custo_slsqp:.4f}",
            )

    st.divider()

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

    st.divider()

    st.subheader(
        "Participação dos ingredientes no custo"
    )

    st.caption(
        "Passe o mouse sobre os ingredientes "
        "para visualizar o custo, a participação "
        "percentual e a quantidade de matéria seca."
    )

    # Gera uma paleta compartilhada pelos dois métodos.
    cores = gerar_cores_categorias(
        dados["ingrediente"].tolist()
    )

    col_highs, col_slsqp = st.columns(2)

    # Gráfico de custos do HiGHS.
    with col_highs:

        if custo_highs > 0:

            figura_highs = grafico_rosca(
                dataframe=dados,
                coluna_categoria="ingrediente",
                coluna_valor="custo_animal_highs",
                coluna_quantidade="kg_ms_animal_highs",
                titulo="HiGHS",
                cores=cores,
            )

            st.plotly_chart(
                figura_highs,
                use_container_width=True,
                key="rosca_custos_highs",
            )

        else:

            st.info(
                "HiGHS: a dieta não possui "
                "custos positivos."
            )

    # Gráfico de custos do SLSQP.
    with col_slsqp:

        if custo_slsqp > 0:

            figura_slsqp = grafico_rosca(
                dataframe=dados,
                coluna_categoria="ingrediente",
                coluna_valor="custo_animal_slsqp",
                coluna_quantidade="kg_ms_animal_slsqp",
                titulo="SLSQP",
                cores=cores,
            )

            st.plotly_chart(
                figura_slsqp,
                use_container_width=True,
                key="rosca_custos_slsqp",
            )

        else:

            st.info(
                "SLSQP: a dieta não possui "
                "custos positivos."
            )

    st.caption(
        "Ingredientes com custo zero permanecem "
        "na composição da dieta, mas não possuem "
        "participação percentual nos custos."
    )

    # Disponibiliza os dados detalhados.
    with st.expander("Visualizar composição detalhada"):

        st.dataframe(
            dados,
            hide_index=True,
        )