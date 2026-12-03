import json
from pathlib import Path

import pandas as pd

import streamlit as st

from copy import deepcopy

def exibir_alimentos() -> None:
    """
    Apresenta a configuração alimentar e
    a biblioteca nutricional NRC.
    """

    st.title("Configuração dos alimentos")

    # Carrega a biblioteca nutricional.
    biblioteca = carregar_biblioteca_nrc()

    # Inicializa a configuração alimentar da sessão.
    if "configuracao_alimentos" not in st.session_state:

        st.session_state["configuracao_alimentos"] = (
            carregar_configuracao_alimentos()
        )

    configuracao = st.session_state[
        "configuracao_alimentos"
    ]

    # Relaciona os alimentos configurados à biblioteca.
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

    # Separa a configuração da consulta nutricional.
    aba_configuracao, aba_biblioteca = st.tabs([
        "Alimentos configurados",
        "Biblioteca nutricional",
    ])

    with aba_configuracao:

        exibir_configuracao_alimentos(alimentos)

    with aba_biblioteca:

        exibir_biblioteca_nutricional(biblioteca)

# Identifica a raiz do projeto RuFaS.
RAIZ_PROJETO = Path(__file__).resolve().parents[2]

PASTA_ALIMENTOS = RAIZ_PROJETO / "input/data/feed"

CAMINHO_CATALOGO = (
    PASTA_ALIMENTOS / "user_feeds.csv"
)

CAMINHO_NRC = (
    PASTA_ALIMENTOS / "NRC_comp.csv"
)

CAMINHO_CONFIGURACAO_PADRAO = (
    PASTA_ALIMENTOS / "experiment_nrc_feed.json"
)

def carregar_biblioteca_nrc() -> pd.DataFrame:
    """
    Carrega a biblioteca de alimentos NRC,
    relacionando a identificação dos alimentos
    com suas características nutricionais.
    """

    # Carrega o catálogo de identificação.
    catalogo = pd.read_csv(CAMINHO_CATALOGO)

    # Carrega a composição nutricional NRC.
    composicao = pd.read_csv(CAMINHO_NRC)

    # Seleciona as informações de identificação.
    identificacao = catalogo[
        [
            "rufas_id",
            "Name",
            "feed_description",
            "Comp_location",
        ]
    ].copy()

    # Relaciona os arquivos pelo ID do alimento.
    biblioteca = composicao.merge(
        identificacao,
        on="rufas_id",
        how="left",
        validate="one_to_one",
    )

    # Verifica se todos os alimentos NRC
    # possuem identificação no catálogo.
    if biblioteca["Name"].isna().any():

        ids_faltantes = biblioteca.loc[
            biblioteca["Name"].isna(),
            "rufas_id",
        ].tolist()

        raise ValueError(
            f"Alimentos sem identificação: {ids_faltantes}"
        )

    # Cria um nome completo para apresentação.
    biblioteca["nome_completo"] = (
        biblioteca["Name"].str.strip()
        + " — "
        + biblioteca["feed_description"]
        .fillna("")
        .str.strip()
    ).str.strip(" —")

    return (
        biblioteca
        .sort_values("rufas_id")
        .reset_index(drop=True)
    )

def carregar_configuracao_alimentos(
    caminho: str | Path = CAMINHO_CONFIGURACAO_PADRAO,
) -> dict:
    """
    Carrega uma configuração alimentar do RuFaS.
    """

    caminho = Path(caminho)

    with caminho.open(
        "r",
        encoding="utf-8",
    ) as arquivo:

        configuracao = json.load(arquivo)

    return configuracao

def carregar_alimentos_configurados(
    configuracao: dict,
    biblioteca: pd.DataFrame,
) -> pd.DataFrame:
    """
    Relaciona os alimentos presentes na configuração
    alimentar com a biblioteca nutricional NRC.
    """

    alimentos = pd.DataFrame(
        configuracao["feeds"]
    )

    # Padroniza a coluna de identificação.
    alimentos = alimentos.rename(
        columns={"feed_type": "rufas_id"}
    )

    # Relaciona os dados econômicos e nutricionais.
    resultado = alimentos.merge(
        biblioteca,
        on="rufas_id",
        how="left",
        validate="one_to_one",
    )

    # Verifica se todos os alimentos configurados
    # existem na biblioteca NRC.
    if resultado["nome_completo"].isna().any():

        ids_invalidos = resultado.loc[
            resultado["nome_completo"].isna(),
            "rufas_id",
        ].tolist()

        raise ValueError(
            f"Alimentos ausentes na biblioteca NRC: "
            f"{ids_invalidos}"
        )

    return (
        resultado
        .sort_values("rufas_id")
        .reset_index(drop=True)
    )

def carregar_nomes_alimentos() -> dict[int, str]:
    """
    Retorna um dicionário relacionando os IDs
    dos alimentos aos seus nomes completos.
    """

    biblioteca = carregar_biblioteca_nrc()

    return (
        biblioteca
        .set_index("rufas_id")["nome_completo"]
        .to_dict()
    )

def exibir_configuracao_alimentos(
    alimentos
) -> None:
    """
    Permite visualizar e editar os preços
    dos alimentos configurados.
    """

    st.subheader("Preços dos alimentos")

    st.write(
        "Personalize os preços dos ingredientes "
        "utilizados na simulação."
    )

    # Seleciona as informações para apresentação.
    tabela = alimentos[[
        "rufas_id",
        "nome_completo",
        "purchased_feed_cost",
        "DM",
        "CP",
        "NDF",
        "TDN",
    ]].copy()

    # Cria a tabela editável.
    tabela_editada = st.data_editor(
        tabela,
        hide_index=True,
        num_rows="fixed",
        use_container_width=True,
        disabled=[
            "rufas_id",
            "nome_completo",
            "DM",
            "CP",
            "NDF",
            "TDN",
        ],
        column_config={
            "rufas_id": "ID",
            "nome_completo": "Alimento",

            "purchased_feed_cost": (
                st.column_config.NumberColumn(
                    "Preço/kg MS",
                    min_value=0.0,
                    step=0.01,
                    format="%.4f",
                    required=True,
                )
            ),

            "DM": "MS (%)",
            "CP": "PB (%)",
            "NDF": "FDN (%)",
            "TDN": "TDN (%)",
        },
        key="editor_precos",
    )

    if st.button(
        "Salvar configuração",
        type="primary",
    ):

        # Verifica se os preços são válidos.
        precos_editados = tabela_editada[
            "purchased_feed_cost"
        ]

        if (
            precos_editados.isna().any()
            or (precos_editados < 0).any()
            or precos_editados.isin([
                float("inf"),
                float("-inf"),
            ]).any()
        ):

            st.error("Existem preços inválidos.")
            return

        # Relaciona os IDs aos novos preços.
        precos = (
            tabela_editada
            .set_index("rufas_id")
            ["purchased_feed_cost"]
            .to_dict()
        )

        configuracao = st.session_state[
            "configuracao_alimentos"
        ]

        # Atualiza somente os preços.
        for alimento in configuracao["feeds"]:

            id_alimento = alimento["feed_type"]

            alimento["purchased_feed_cost"] = float(
                precos[id_alimento]
            )

        st.session_state[
            "configuracao_alimentos"
        ] = configuracao

        st.success(
            "Configuração salva na sessão."
        )

def exibir_biblioteca_nutricional(
    biblioteca
) -> None:
    """
    Permite consultar os alimentos e suas
    características nutricionais.
    """

    st.subheader("Biblioteca nutricional NRC")

    pesquisa = st.text_input(
        "Pesquisar alimento",
        placeholder="Ex.: CORN, SOYBEAN, ALFALFA",
    )

    dados = biblioteca.copy()

    # Filtra pelo nome do alimento.
    if pesquisa.strip():

        dados = dados[
            dados["nome_completo"].str.contains(
                pesquisa.strip(),
                case=False,
                regex=False,
                na=False,
            )
        ]

    st.caption(
        f"{len(dados)} alimentos encontrados."
    )

    colunas = [
        "rufas_id",
        "nome_completo",
        "Fd_Category",
        "feed_type",
        "DM",
        "CP",
        "NDF",
        "TDN",
        "calcium",
        "phosphorus",
    ]

    st.dataframe(
        dados[colunas],
        hide_index=True,
        use_container_width=True,
        column_config={
            "rufas_id": "ID",
            "nome_completo": "Alimento",
            "Fd_Category": "Categoria",
            "feed_type": "Tipo",
            "DM": "MS (%)",
            "CP": "PB (%)",
            "NDF": "FDN (%)",
            "TDN": "TDN (%)",
            "calcium": "Cálcio",
            "phosphorus": "Fósforo",
        },
    )

def atualizar_alimentos_configurados(
    configuracao: dict,
    ids_selecionados: list[int],
) -> dict:
    """
    Atualiza os alimentos da propriedade,
    preservando os parâmetros existentes e
    protegendo os alimentos obrigatórios.
    """

    nova_configuracao = deepcopy(configuracao)

    ids_selecionados = set(ids_selecionados)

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

    # Impede a remoção dos alimentos obrigatórios.
    ids_ausentes = ids_obrigatorios - ids_selecionados

    if ids_ausentes:

        raise ValueError(
            "Não é possível remover os alimentos "
            f"obrigatórios dos bezerros: {sorted(ids_ausentes)}."
        )

    # Relaciona os alimentos existentes aos seus IDs.
    alimentos_existentes = {
        alimento["feed_type"]: alimento
        for alimento in configuracao["feeds"]
    }

    novos_alimentos = []

    for id_alimento in sorted(ids_selecionados):

        if id_alimento in alimentos_existentes:

            alimento = deepcopy(
                alimentos_existentes[id_alimento]
            )

        else:

            alimento = {
                "feed_type": int(id_alimento),
                "purchased_feed_cost": 0.0,
                "buffer": 0.15,
                "runtime_purchase_allowance": 1000.0,
                "advance_purchase_allowance": 1000000.0,
                "planning_cycle_allowance": 1000.0,
            }

        novos_alimentos.append(alimento)

    nova_configuracao["feeds"] = novos_alimentos

    return nova_configuracao

def atualizar_alimentos_categoria(
    configuracao: dict,
    categoria: str,
    ids_selecionados: list[int],
) -> dict:
    """
    Atualiza os alimentos permitidos para uma
    categoria animal no modo de otimização.
    """

    categorias_permitidas = {
        "growing",
        "close_up",
        "lac_cow",
    }

    # Protege as categorias não personalizáveis.
    if categoria not in categorias_permitidas:

        raise ValueError(
            f"Categoria não personalizável: {categoria}"
        )

    ids_selecionados = [
        int(id_alimento)
        for id_alimento in sorted(set(ids_selecionados))
    ]

    # Verifica se existem alimentos selecionados.
    if not ids_selecionados:

        raise ValueError(
            "Selecione pelo menos um alimento."
        )

    # Recupera os alimentos cadastrados.
    ids_disponiveis = {
        alimento["feed_type"]
        for alimento in configuracao["feeds"]
    }

    # Verifica se os alimentos estão cadastrados.
    ids_invalidos = (
        set(ids_selecionados) - ids_disponiveis
    )

    if ids_invalidos:

        raise ValueError(
            f"Alimentos não cadastrados: {ids_invalidos}"
        )

    nova_configuracao = deepcopy(configuracao)

    # Localiza a categoria animal.
    for dieta in nova_configuracao["rations"]:

        if dieta["animal_combination"] != categoria:
            continue

        # Percentuais mantidos por compatibilidade
        # com a estrutura do JSON original.
        percentual = 100.0 / len(ids_selecionados)

        dieta["feeds"] = [
            {
                "feed_type": id_alimento,
                "ration_percentage": percentual,
            }
            for id_alimento in ids_selecionados
        ]

        return nova_configuracao

    raise ValueError(
        f"Categoria não encontrada: {categoria}"
    )