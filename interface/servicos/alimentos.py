import json
from pathlib import Path
from copy import deepcopy

import pandas as pd


# Identifica a raiz do projeto RuFaS.
RAIZ_PROJETO = Path(__file__).resolve().parents[2]

PASTA_ALIMENTOS = RAIZ_PROJETO / "input/data/feed"

CAMINHO_CATALOGO = PASTA_ALIMENTOS / "user_feeds.csv"

CAMINHO_NRC = PASTA_ALIMENTOS / "NRC_comp.csv"

CAMINHO_CONFIGURACAO_PADRAO = (
    PASTA_ALIMENTOS / "experiment_nrc_feed.json"
)


def carregar_biblioteca_nrc() -> pd.DataFrame:
    """
    Relaciona a identificação dos alimentos
    com suas características nutricionais.
    """

    catalogo = pd.read_csv(CAMINHO_CATALOGO)

    composicao = pd.read_csv(CAMINHO_NRC)

    identificacao = catalogo[[
        "rufas_id",
        "Name",
        "feed_description",
        "Comp_location",
    ]].copy()

    biblioteca = composicao.merge(
        identificacao,
        on="rufas_id",
        how="left",
        validate="one_to_one",
    )

    # Verifica alimentos sem identificação.
    if biblioteca["Name"].isna().any():

        ids_faltantes = biblioteca.loc[
            biblioteca["Name"].isna(),
            "rufas_id",
        ].tolist()

        raise ValueError(
            f"Alimentos sem identificação: {ids_faltantes}"
        )

    # Cria o nome completo para apresentação.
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
    Relaciona os alimentos configurados
    com a biblioteca nutricional NRC.
    """

    alimentos = pd.DataFrame(
        configuracao["feeds"]
    )

    alimentos = alimentos.rename(
        columns={"feed_type": "rufas_id"}
    )

    resultado = alimentos.merge(
        biblioteca,
        on="rufas_id",
        how="left",
        validate="one_to_one",
    )

    # Verifica alimentos ausentes na biblioteca.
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
    Relaciona os IDs dos alimentos
    aos seus nomes completos.
    """

    biblioteca = carregar_biblioteca_nrc()

    return (
        biblioteca
        .set_index("rufas_id")["nome_completo"]
        .to_dict()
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

    ids_ausentes = ids_obrigatorios - ids_selecionados

    if ids_ausentes:

        raise ValueError(
            "Não é possível remover os alimentos "
            f"obrigatórios dos bezerros: {sorted(ids_ausentes)}."
        )

    # Relaciona os alimentos existentes aos IDs.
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

    # Protege a categoria dos bezerros.
    if categoria not in categorias_permitidas:

        raise ValueError(
            f"Categoria não personalizável: {categoria}"
        )

    ids_selecionados = [
        int(id_alimento)
        for id_alimento in sorted(set(ids_selecionados))
    ]

    # Verifica se existem ingredientes selecionados.
    if not ids_selecionados:

        raise ValueError(
            "Selecione pelo menos um alimento."
        )

    # Recupera os alimentos cadastrados.
    ids_disponiveis = {
        alimento["feed_type"]
        for alimento in configuracao["feeds"]
    }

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

        # Percentuais utilizados apenas para
        # compatibilidade com o JSON original.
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