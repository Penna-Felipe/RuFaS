import pandas as pd
import streamlit as st

from interface.servicos.alimentos import (
    atualizar_alimentos_categoria,
)


CATEGORIAS_EDITAVEIS = {
    "growing": "Crescimento",
    "close_up": "Pré-parto",
    "lac_cow": "Vacas em lactação",
}


def exibir_categorias(
    alimentos: pd.DataFrame,
) -> None:
    """
    Permite configurar os ingredientes disponíveis
    para cada categoria animal.
    """

    st.subheader("Dietas por categoria animal")

    st.caption(
        "Selecione os alimentos que poderão ser "
        "utilizados pelos otimizadores."
    )

    configuracao = st.session_state[
        "configuracao_alimentos"
    ]

    # Relaciona os alimentos cadastrados aos nomes.
    nomes = (
        alimentos
        .set_index("rufas_id")["nome_completo"]
        .to_dict()
    )

    # Apresenta a configuração protegida dos bezerros.
    with st.container(border=True):

        st.markdown("### Bezerros")

        st.caption(
            "Dieta experimental padrão protegida. "
            "Não participa da otimização."
        )

        st.write("Leite integral — 50%")
        st.write("Concentrado inicial — 50%")

    st.divider()

    # Seleciona a categoria animal.
    categoria = st.selectbox(
        "Categoria animal",
        options=list(CATEGORIAS_EDITAVEIS),
        format_func=lambda valor: (
            CATEGORIAS_EDITAVEIS[valor]
        ),
        key="categoria_alimentos",
    )

    # Localiza a configuração da categoria.
    dieta = next(
        dieta
        for dieta in configuracao["rations"]
        if dieta["animal_combination"] == categoria
    )

    # Recupera os alimentos atualmente associados.
    ids_atuais = [
        alimento["feed_type"]
        for alimento in dieta["feeds"]
    ]

    # Identifica alimentos que foram removidos
    # da configuração geral.
    ids_ausentes = set(ids_atuais) - set(nomes)

    if ids_ausentes:

        st.warning(
            "Alguns ingredientes desta categoria "
            "foram removidos da lista de alimentos "
            "da propriedade. Atualize a seleção."
        )

    # Mantém somente os alimentos cadastrados.
    ids_validos = [
        id_alimento
        for id_alimento in ids_atuais
        if id_alimento in nomes
    ]

    # Seletor de ingredientes por categoria.
    selecionados = st.multiselect(
        "Ingredientes permitidos",
        options=list(nomes.keys()),
        default=ids_validos,
        format_func=lambda valor: (
            f"{valor} — {nomes[valor]}"
        ),
        key=f"ingredientes_{categoria}",
    )

    st.caption(
        f"{len(selecionados)} ingredientes selecionados."
    )

    if st.button(
        "Salvar categoria",
        type="primary",
    ):

        try:

            nova_configuracao = (
                atualizar_alimentos_categoria(
                    configuracao,
                    categoria,
                    selecionados,
                )
            )

            st.session_state[
                "configuracao_alimentos"
            ] = nova_configuracao

            st.success(
                "Categoria atualizada com sucesso!"
            )

        except ValueError as erro:

            st.error(str(erro))