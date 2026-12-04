from copy import deepcopy

import pandas as pd
import streamlit as st

from interface.servicos.alimentos import (
    atualizar_alimentos_categoria,
    carregar_configuracao_alimentos,
)


CATEGORIAS_EDITAVEIS = {
    "growing": "Crescimento",
    "close_up": "Pré-parto",
    "lac_cow": "Vacas em lactação",
}


def restaurar_categoria(categoria: str) -> None:
    """
    Restaura somente a configuração da categoria
    animal selecionada.
    """

    configuracao_padrao = (
        carregar_configuracao_alimentos()
    )

    configuracao_atual = deepcopy(
        st.session_state["configuracao_alimentos"]
    )

    # Recupera a dieta original da categoria.
    dieta_padrao = next(
        dieta
        for dieta in configuracao_padrao["rations"]
        if dieta["animal_combination"] == categoria
    )

    # Recupera os alimentos cadastrados na propriedade.
    ids_disponiveis = {
        alimento["feed_type"]
        for alimento in configuracao_atual["feeds"]
    }

    # Identifica os ingredientes padrão disponíveis.
    ids_padrao = [
        alimento["feed_type"]
        for alimento in dieta_padrao["feeds"]
    ]

    ids_ausentes = set(ids_padrao) - ids_disponiveis

    # Impede restaurar ingredientes que não estão cadastrados.
    if ids_ausentes:

        st.session_state["mensagem_categoria"] = (
            "erro",
            "Não foi possível restaurar a categoria. "
            "Adicione novamente os alimentos de IDs: "
            f"{sorted(ids_ausentes)}."
        )

        return

    # Restaura somente a categoria selecionada.
    for indice, dieta in enumerate(
        configuracao_atual["rations"]
    ):

        if dieta["animal_combination"] == categoria:

            configuracao_atual["rations"][indice] = (
                deepcopy(dieta_padrao)
            )

            break

    st.session_state["configuracao_alimentos"] = (
        configuracao_atual
    )

    # Sincroniza o seletor visual.
    st.session_state[f"ingredientes_{categoria}"] = (
        ids_padrao
    )

    st.session_state["mensagem_categoria"] = (
        "sucesso",
        "Categoria restaurada com sucesso!"
    )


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

    nomes = (
        alimentos
        .set_index("rufas_id")["nome_completo"]
        .to_dict()
    )

    # Apresenta a dieta protegida dos bezerros.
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

    # Localiza a dieta atual.
    dieta = next(
        dieta
        for dieta in configuracao["rations"]
        if dieta["animal_combination"] == categoria
    )

    ids_atuais = [
        alimento["feed_type"]
        for alimento in dieta["feeds"]
    ]

    # Verifica alimentos removidos da configuração geral.
    ids_ausentes = set(ids_atuais) - set(nomes)

    if ids_ausentes:

        st.warning(
            "Alguns ingredientes desta categoria "
            "foram removidos da lista de alimentos "
            "da propriedade. Atualize a seleção."
        )

    ids_validos = [
        id_alimento
        for id_alimento in ids_atuais
        if id_alimento in nomes
    ]

    chave = f"ingredientes_{categoria}"

    # Inicializa o estado do seletor.
    if chave not in st.session_state:

        st.session_state[chave] = ids_validos

    selecionados = st.multiselect(
        "Ingredientes permitidos",
        options=list(nomes.keys()),
        format_func=lambda valor: (
            f"{valor} — {nomes[valor]}"
        ),
        key=chave,
    )

    st.caption(
        f"{len(selecionados)} ingredientes selecionados."
    )

    col1, col2 = st.columns(2)

    # Salva a categoria.
    with col1:

        if st.button(
            "Salvar categoria",
            type="primary",
            disabled=not selecionados,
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

                st.session_state["mensagem_categoria"] = (
                    "sucesso",
                    "Categoria atualizada com sucesso!"
                )

                st.rerun()

            except ValueError as erro:

                st.error(str(erro))

    # Restaura somente a categoria selecionada.
    with col2:

        st.button(
            "Restaurar categoria",
            on_click=restaurar_categoria,
            args=(categoria,),
        )

    # Apresenta o resultado da operação.
    mensagem = st.session_state.pop(
        "mensagem_categoria",
        None,
    )

    if mensagem:

        tipo, texto = mensagem

        if tipo == "sucesso":

            st.success(texto)

        else:

            st.error(texto)