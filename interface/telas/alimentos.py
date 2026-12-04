from copy import deepcopy

import pandas as pd
import streamlit as st

from interface.servicos.alimentos import (
    carregar_biblioteca_nrc,
    carregar_configuracao_alimentos,
    carregar_alimentos_configurados,
    atualizar_alimentos_configurados,
)

from interface.servicos.validacoes import (
    validar_configuracao_alimentar,
)

from interface.telas.categorias import (
    exibir_categorias,
)


def exibir_edicao_alimentos(
    alimentos: pd.DataFrame,
) -> None:
    """
    Permite editar e restaurar os preços de compra
    e as quantidades disponíveis em estoque.
    """

    st.subheader("Alimentos da propriedade")

    st.info(
        "Clique duas vezes nas células de preço "
        "ou estoque para editar seus valores."
    )

    # Inicializa o estoque.
    if "estoque_alimentos" not in st.session_state:

        st.session_state["estoque_alimentos"] = {}

    # Controla a reinicialização do editor.
    if "versao_editor_alimentos" not in st.session_state:

        st.session_state["versao_editor_alimentos"] = 0

    estoque = st.session_state["estoque_alimentos"]

    # Seleciona as informações da tabela.
    tabela = alimentos[[
        "rufas_id",
        "nome_completo",
        "purchased_feed_cost",
    ]].copy()

    tabela["estoque_kg_ms"] = (
        tabela["rufas_id"]
        .map(estoque)
        .fillna(0.0)
    )

    # Cria a tabela editável.
    tabela_editada = st.data_editor(
        tabela,
        hide_index=True,
        use_container_width=True,
        num_rows="fixed",

        key=(
            f"editor_alimentos_"
            f"{st.session_state['versao_editor_alimentos']}"
        ),

        disabled=[
            "rufas_id",
            "nome_completo",
        ],

        column_config={
            "rufas_id": "ID",

            "nome_completo": (
                st.column_config.TextColumn(
                    "Alimento",
                    width="large",
                )
            ),

            "purchased_feed_cost": (
                st.column_config.NumberColumn(
                    "Preço/kg MS",
                    help="Preço de compra por kg de matéria seca.",
                    min_value=0.0,
                    step=0.01,
                    format="%.2f",
                    required=True,
                    width="medium",
                )
            ),

            "estoque_kg_ms": (
                st.column_config.NumberColumn(
                    "Estoque (kg MS)",
                    help="Quantidade disponível em matéria seca.",
                    min_value=0.0,
                    step=0.01,
                    format="%.2f",
                    required=True,
                    width="medium",
                )
            ),
        },
    )

    col1, col2 = st.columns(2)

    # Botão para salvar as alterações.
    with col1:

        if st.button(
            "Salvar preços e estoque",
            type="primary",
        ):

            valores = tabela_editada[[
                "purchased_feed_cost",
                "estoque_kg_ms",
            ]]

            # Valida os valores informados.
            if (
                valores.isna().any().any()
                or (valores < 0).any().any()
                or valores.isin([
                    float("inf"),
                    float("-inf"),
                ]).any().any()
            ):

                st.error(
                    "Existem preços ou quantidades inválidos."
                )

                return

            configuracao = deepcopy(
                st.session_state[
                    "configuracao_alimentos"
                ]
            )

            # Relaciona os preços aos IDs.
            precos = (
                tabela_editada
                .set_index("rufas_id")
                ["purchased_feed_cost"]
                .to_dict()
            )

            # Atualiza os preços.
            for alimento in configuracao["feeds"]:

                id_alimento = alimento["feed_type"]

                alimento["purchased_feed_cost"] = float(
                    precos[id_alimento]
                )

            st.session_state[
                "configuracao_alimentos"
            ] = configuracao

            # Salva o estoque.
            st.session_state["estoque_alimentos"] = (
                tabela_editada
                .set_index("rufas_id")
                ["estoque_kg_ms"]
                .to_dict()
            )

            st.session_state[
                "versao_editor_alimentos"
            ] += 1

            st.rerun()

    # Botão para restaurar apenas preços e estoque.
    with col2:

        if st.button(
            "Restaurar preços e estoque",
        ):

            configuracao_padrao = (
                carregar_configuracao_alimentos()
            )

            configuracao_atual = deepcopy(
                st.session_state[
                    "configuracao_alimentos"
                ]
            )

            # Recupera os preços originais.
            precos_padrao = {
                alimento["feed_type"]:
                alimento["purchased_feed_cost"]

                for alimento in configuracao_padrao["feeds"]
            }

            # Restaura os preços sem remover alimentos.
            for alimento in configuracao_atual["feeds"]:

                id_alimento = alimento["feed_type"]

                alimento["purchased_feed_cost"] = (
                    precos_padrao.get(id_alimento, 0.0)
                )

            st.session_state[
                "configuracao_alimentos"
            ] = configuracao_atual

            # Zera o estoque.
            st.session_state["estoque_alimentos"] = {}

            # Reinicializa a tabela editável.
            st.session_state[
                "versao_editor_alimentos"
            ] += 1

            st.rerun()


def exibir_selecao_alimentos(
    biblioteca: pd.DataFrame,
    configuracao: dict,
) -> None:
    """
    Permite selecionar os alimentos utilizados
    na propriedade a partir da biblioteca NRC.
    """

    st.subheader("Selecionar alimentos")

    st.caption(
        "Selecione os alimentos disponíveis na propriedade "
        "ou que poderão ser adquiridos."
    )

    nomes = (
        biblioteca
        .set_index("rufas_id")["nome_completo"]
        .to_dict()
    )

    # Recupera os alimentos obrigatórios dos bezerros.
    dieta_bezerros = next(
        dieta
        for dieta in configuracao["rations"]
        if dieta["animal_combination"] == "calf"
    )

    ids_obrigatorios = {
        alimento["feed_type"]
        for alimento in dieta_bezerros["feeds"]
    }

    nomes_obrigatorios = [
        nomes.get(id_alimento, str(id_alimento))
        for id_alimento in sorted(ids_obrigatorios)
    ]

    st.info(
        "Os seguintes alimentos são obrigatórios "
        "para a dieta padrão dos bezerros: "
        + "; ".join(nomes_obrigatorios)
    )

    # Inicializa o estado do seletor.
    if "selecao_alimentos" not in st.session_state:

        st.session_state["selecao_alimentos"] = [
            alimento["feed_type"]
            for alimento in configuracao["feeds"]
        ]

    # Restaura a configuração original.
    def restaurar_padrao():

        configuracao_padrao = (
            carregar_configuracao_alimentos()
        )

        st.session_state[
            "configuracao_alimentos"
        ] = configuracao_padrao

        st.session_state["selecao_alimentos"] = [
            alimento["feed_type"]
            for alimento in configuracao_padrao["feeds"]
        ]

        st.session_state["estoque_alimentos"] = {}

        st.session_state["versao_editor_alimentos"] = (
            st.session_state.get(
                "versao_editor_alimentos", 0
            ) + 1
        )

        # Reinicializa os seletores das categorias.
        for categoria in [
            "growing",
            "close_up",
            "lac_cow",
        ]:

            st.session_state.pop(
                f"ingredientes_{categoria}",
                None,
            )

    # Seletor de alimentos.
    selecionados = st.multiselect(
        "Alimentos da propriedade",
        options=list(nomes.keys()),
        format_func=lambda valor: (
            f"{valor} — {nomes[valor]}"
        ),
        key="selecao_alimentos",
    )

    # Identifica alimentos obrigatórios removidos.
    ids_ausentes = (
        ids_obrigatorios - set(selecionados)
    )

    if ids_ausentes:

        nomes_ausentes = [
            nomes.get(id_alimento, str(id_alimento))
            for id_alimento in sorted(ids_ausentes)
        ]

        st.error(
            "Alimentos obrigatórios removidos: "
            + "; ".join(nomes_ausentes)
        )

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "Salvar seleção",
            type="primary",
            disabled=bool(ids_ausentes),
        ):

            try:

                nova_configuracao = (
                    atualizar_alimentos_configurados(
                        configuracao,
                        selecionados,
                    )
                )

                st.session_state[
                    "configuracao_alimentos"
                ] = nova_configuracao

                # Remove estoques de alimentos excluídos.
                estoque = st.session_state.get(
                    "estoque_alimentos", {}
                )

                st.session_state["estoque_alimentos"] = {
                    id_alimento: quantidade
                    for id_alimento, quantidade
                    in estoque.items()
                    if id_alimento in selecionados
                }

                # Reinicializa a tabela de edição.
                st.session_state["versao_editor_alimentos"] = (
                    st.session_state.get(
                        "versao_editor_alimentos", 0
                    ) + 1
                )

                # Reinicializa os seletores das categorias.
                for categoria in [
                    "growing",
                    "close_up",
                    "lac_cow",
                ]:

                    st.session_state.pop(
                        f"ingredientes_{categoria}",
                        None,
                    )

                st.rerun()

            except ValueError as erro:

                st.error(str(erro))

    with col2:

        st.button(
            "Restaurar padrão",
            on_click=restaurar_padrao,
        )


def exibir_alimentos() -> None:
    """
    Página principal de configuração dos alimentos.
    """

    st.title("Configuração dos alimentos")

    st.write(
        "Consulte e personalize os alimentos "
        "utilizados na simulação."
    )

    # Carrega a biblioteca nutricional NRC.
    biblioteca = carregar_biblioteca_nrc()

    # Inicializa a configuração da sessão.
    if "configuracao_alimentos" not in st.session_state:

        st.session_state["configuracao_alimentos"] = (
            carregar_configuracao_alimentos()
        )

    configuracao = st.session_state[
        "configuracao_alimentos"
    ]

    # Relaciona a configuração à biblioteca.
    alimentos = carregar_alimentos_configurados(
        configuracao,
        biblioteca,
    )

    # Indicadores gerais.
    col1, col2 = st.columns(2)

    col1.metric(
        "Alimentos na biblioteca NRC",
        len(biblioteca),
    )

    col2.metric(
        "Alimentos configurados",
        len(alimentos),
    )

    st.divider()

       # Valida a configuração antes de criar as abas.
    resultado = validar_configuracao_alimentar(
        configuracao=st.session_state[
            "configuracao_alimentos"
        ],
        biblioteca=biblioteca,
        estoque=st.session_state.get(
            "estoque_alimentos", {}
        ),
    )

    # Contabiliza os erros e avisos.
    total_erros = len(resultado["erros"])
    total_avisos = len(resultado["avisos"])

    # Cria o título dinâmico da aba.
    titulo_validacao = "Validação"

    if total_erros > 0:
        titulo_validacao += f" 🔴 {total_erros}"

    if total_avisos > 0:
        titulo_validacao += f" 🟡 {total_avisos}"

    if total_erros == 0 and total_avisos == 0:
        titulo_validacao += " 🟢"

    # Cria as quatro abas da página.
    (
        aba_configuracao,
        aba_biblioteca,
        aba_categorias,
        aba_validacao,
    ) = st.tabs([
        "Alimentos configurados",
        "Biblioteca nutricional",
        "Dietas por categoria",
        titulo_validacao,
    ])

    with aba_configuracao:

        exibir_selecao_alimentos(
            biblioteca,
            configuracao,
        )

        st.divider()

        exibir_edicao_alimentos(alimentos)

    with aba_biblioteca:

        st.subheader("Biblioteca nutricional NRC")

        st.dataframe(
            biblioteca,
            hide_index=True,
            use_container_width=True,
        )

    with aba_categorias:

        exibir_categorias(alimentos)

    with aba_validacao:

        st.subheader("Validação da configuração")

        col1, col2 = st.columns(2)

        col1.metric(
            "Erros encontrados",
            total_erros,
        )

        col2.metric(
            "Avisos encontrados",
            total_avisos,
        )

        st.divider()

        # Configuração com erros estruturais.
        if total_erros > 0:

            st.error(
                "A configuração possui erros que "
                "precisam ser corrigidos antes da simulação."
            )

            st.markdown("### Erros")

            for erro in resultado["erros"]:

                st.error(erro)

        # Configuração com avisos, mas sem erros.
        elif total_avisos > 0:

            st.warning(
                "A configuração pode ser utilizada, "
                "mas existem avisos que devem ser revisados."
            )

        # Configuração sem erros ou avisos.
        else:

            st.success(
                "Configuração pronta para simulação! "
                "Nenhum erro ou aviso encontrado."
            )

        # Apresenta os detalhes dos avisos.
        if total_avisos > 0:

            st.markdown("### Avisos")

            for aviso in resultado["avisos"]:

                st.warning(aviso)

        st.caption(
            "A ausência de erros não garante a viabilidade "
            "nutricional da dieta. A avaliação definitiva "
            "será realizada durante a otimização."
        )

        st.divider()

        # Define o texto do botão de navegação.
        texto_botao = (
            "Ir para simulação com avisos"
            if total_avisos > 0 and total_erros == 0
            else "Ir para simulação"
        )

        # Navega para a página de simulação.
        def ir_para_simulacao():

            st.session_state["pagina_navegacao"] = (
                "Simulação"
            )

        st.button(
            texto_botao,
            type="primary",
            disabled=total_erros > 0,
            on_click=ir_para_simulacao,
            key="ir_para_simulacao",
        )