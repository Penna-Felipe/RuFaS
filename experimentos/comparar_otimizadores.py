from pathlib import Path

import pandas as pd

from experimentos.extrair_resultados import (
    extrair_simulacao,
    gerar_resumo_simulacao,
    resumir_otimizacao_por_baia,
    validar_metricas_otimizacao,
)

def comparar_resumos(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara os principais indicadores das simulações
    realizadas com HiGHS e SLSQP.

    Utiliza o SLSQP como referência para o cálculo
    das diferenças percentuais.
    """

    resumo_highs = gerar_resumo_simulacao(highs)
    resumo_slsqp = gerar_resumo_simulacao(slsqp)

    registros = []

    for indicador, valor_highs in resumo_highs.items():

        valor_slsqp = resumo_slsqp[indicador]

        diferenca = None
        diferenca_percentual = None

        if valor_highs is not None and valor_slsqp is not None:

            diferenca = valor_highs - valor_slsqp

            if valor_slsqp != 0:
                diferenca_percentual = (
                    diferenca / valor_slsqp * 100
                )

        registros.append({
            "indicador": indicador,
            "highs": valor_highs,
            "slsqp": valor_slsqp,
            "diferenca": diferenca,
            "diferenca_percentual": diferenca_percentual,
        })

    return pd.DataFrame(registros)

def comparar_resultados_diarios(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara diariamente a produção de leite,
    a matéria seca e o custo alimentar do rebanho.
    """

    # Reúne produção e custos de cada simulação.
    diario_highs = highs["producao"].merge(
        highs["custos_rebanho"],
        on="dia",
        validate="one_to_one"
    )

    diario_slsqp = slsqp["producao"].merge(
        slsqp["custos_rebanho"],
        on="dia",
        validate="one_to_one"
    )

    # Associa os resultados dos dois métodos pelo dia.
    comparacao = diario_highs.merge(
        diario_slsqp,
        on="dia",
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    # Garante que os dias estejam presentes nos dois métodos.
    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "Os dias das duas simulações são incompatíveis."
        )

    comparacao = comparacao.drop(columns="_merge")

    # Calcula as diferenças entre os métodos.
    indicadores = [
        "leite_kg",
        "materia_seca_rebanho",
        "custo_rebanho",
    ]

    for indicador in indicadores:

        comparacao[f"{indicador}_diferenca"] = (
            comparacao[f"{indicador}_highs"]
            - comparacao[f"{indicador}_slsqp"]
        )

    return comparacao.sort_values("dia").reset_index(drop=True)

def comparar_custos_por_baia(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara diariamente os custos e as quantidades
    de matéria seca de cada baia.
    """

    chaves = ["dia", "id_baia", "categoria"]

    comparacao = highs["custos_baias"].merge(
        slsqp["custos_baias"],
        on=chaves,
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    # Verifica se os registros correspondem.
    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "As baias das duas simulações são incompatíveis."
        )

    comparacao = comparacao.drop(columns="_merge")

    indicadores = [
        "materia_seca_animal",
        "materia_seca_baia",
        "custo_animal",
        "custo_baia",
    ]

    for indicador in indicadores:

        comparacao[f"{indicador}_diferenca"] = (
            comparacao[f"{indicador}_highs"]
            - comparacao[f"{indicador}_slsqp"]
        )

    # Calcula a diferença percentual do custo da baia.
    referencia = comparacao["custo_baia_slsqp"]

    comparacao["custo_baia_diferenca_percentual"] = (
        comparacao["custo_baia_diferenca"]
        / referencia.where(referencia != 0)
        * 100
    )

    return (
        comparacao
        .sort_values(chaves)
        .reset_index(drop=True)
    )

def comparar_dietas(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara a composição e os custos dos ingredientes
    das dietas encontradas pelos dois otimizadores.
    """

    chaves = [
        "dia",
        "id_baia",
        "categoria",
        "id_alimento",
    ]

    comparacao = highs["custos"].merge(
        slsqp["custos"],
        on=chaves,
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    # Verifica se os ingredientes correspondem.
    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "Os registros de ingredientes são incompatíveis."
        )

    comparacao = comparacao.drop(columns="_merge")

    indicadores = [
        "kg_ms_animal",
        "kg_ms_baia",
        "custo_animal",
        "custo_baia",
    ]

    # Calcula as diferenças de quantidade e custo.
    for indicador in indicadores:

        comparacao[f"{indicador}_diferenca"] = (
            comparacao[f"{indicador}_highs"]
            - comparacao[f"{indicador}_slsqp"]
        )

    return (
        comparacao
        .sort_values(chaves)
        .reset_index(drop=True)
    )

def resumir_diferencas_por_ingrediente(
    comparacao_dietas: pd.DataFrame
) -> pd.DataFrame:
    """
    Calcula as diferenças acumuladas de quantidade
    e custo de cada ingrediente por baia.
    """

    resumo = (
        comparacao_dietas.groupby(
            ["id_baia", "categoria", "id_alimento"],
            as_index=False
        )
        .agg(
            kg_ms_highs=("kg_ms_baia_highs", "sum"),
            kg_ms_slsqp=("kg_ms_baia_slsqp", "sum"),
            kg_ms_diferenca=("kg_ms_baia_diferenca", "sum"),

            custo_highs=("custo_baia_highs", "sum"),
            custo_slsqp=("custo_baia_slsqp", "sum"),
            custo_diferenca=("custo_baia_diferenca", "sum"),
        )
    )

    return resumo.sort_values(
        ["id_baia", "custo_diferenca"],
        ascending=[True, False]
    ).reset_index(drop=True)

def comparar_balanco_nutricional(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara as exigências, ofertas e diferenças
    nutricionais dos dois otimizadores.
    """

    chaves = [
        "dia",
        "id_baia",
        "categoria",
        "nutriente",
        "unidade",
    ]

    comparacao = highs["balanco"].merge(
        slsqp["balanco"],
        on=chaves,
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    # Verifica a correspondência dos registros.
    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "Os balanços nutricionais são incompatíveis."
        )

    comparacao = comparacao.drop(columns="_merge")

    # Diferença entre as exigências nutricionais.
    comparacao["exigencia_diferenca"] = (
        comparacao["exigencia_highs"]
        - comparacao["exigencia_slsqp"]
    )

    # Diferença entre as ofertas nutricionais.
    comparacao["oferta_diferenca"] = (
        comparacao["oferta_highs"]
        - comparacao["oferta_slsqp"]
    )

    # Diferença entre os balanços nutricionais.
    comparacao["balanco_diferenca"] = (
        comparacao["diferenca_highs"]
        - comparacao["diferenca_slsqp"]
    )

    return (
        comparacao
        .sort_values(chaves)
        .reset_index(drop=True)
    )

def comparar_avaliacao_nutricional(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara as margens e a aprovação individual
    das restrições nutricionais.
    """

    chaves = [
        "dia",
        "id_baia",
        "categoria",
        "restricao",
        "unidade",
    ]

    comparacao = highs["avaliacao"].merge(
        slsqp["avaliacao"],
        on=chaves,
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "As avaliações nutricionais são incompatíveis."
        )

    comparacao = comparacao.drop(columns="_merge")

    # Diferença entre as margens das restrições.
    comparacao["margem_diferenca"] = (
        comparacao["margem_highs"]
        - comparacao["margem_slsqp"]
    )

    # Identifica divergências na aprovação.
    comparacao["aprovacao_divergente"] = (
        comparacao["aprovado_highs"]
        != comparacao["aprovado_slsqp"]
    )

    return (
        comparacao
        .sort_values(chaves)
        .reset_index(drop=True)
    )

def comparar_validacao_nutricional(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara a aprovação nutricional geral das dietas
    encontradas pelos dois otimizadores.
    """

    chaves = ["dia", "id_baia", "categoria"]

    comparacao = highs["validacao"].merge(
        slsqp["validacao"],
        on=chaves,
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "As validações nutricionais são incompatíveis."
        )

    comparacao = comparacao.drop(columns="_merge")

    # Identifica diferenças na aprovação das dietas.
    comparacao["validacao_divergente"] = (
        comparacao["dieta_aprovada_highs"]
        != comparacao["dieta_aprovada_slsqp"]
    )

    return (
        comparacao
        .sort_values(chaves)
        .reset_index(drop=True)
    )

def comparar_desempenho_por_baia(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """
    Compara o desempenho computacional dos
    otimizadores por baia.
    """

    resumo_highs = resumir_otimizacao_por_baia(
        highs["metricas_otimizacao"]
    )

    resumo_slsqp = resumir_otimizacao_por_baia(
        slsqp["metricas_otimizacao"]
    )

    chaves = ["id_baia", "categoria"]

    comparacao = resumo_highs.merge(
        resumo_slsqp,
        on=chaves,
        suffixes=("_highs", "_slsqp"),
        how="outer",
        validate="one_to_one",
        indicator=True
    )

    # Verifica a compatibilidade entre as baias.
    if (comparacao["_merge"] != "both").any():
        raise ValueError(
            "Baias incompatíveis na comparação computacional."
        )

    comparacao = comparacao.drop(columns="_merge")

    # Calcula as diferenças entre os métodos.
    indicadores = [
        "total_tentativas",
        "tentativas_sucesso",
        "tentativas_falha",
        "taxa_sucesso",
        "tempo_preparacao_s",
        "tempo_metodo_s",
        "tempo_otimizacao_s",
        "tempo_medio_tentativa_s",
        "tempo_mediano_tentativa_s",
    ]

    for indicador in indicadores:

        comparacao[f"{indicador}_diferenca"] = (
            comparacao[f"{indicador}_highs"]
            - comparacao[f"{indicador}_slsqp"]
        )

    # Calcula o speedup acumulado de cada baia.
    comparacao["speedup"] = (
        comparacao["tempo_otimizacao_s_slsqp"]
        / comparacao["tempo_otimizacao_s_highs"].where(
            comparacao["tempo_otimizacao_s_highs"] > 0
        )
    )

    return (
        comparacao
        .sort_values(chaves)
        .reset_index(drop=True)
    )

def comparar_simulacoes(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> dict[str, pd.DataFrame]:
    """
    Reúne todas as comparações entre as simulações
    realizadas com HiGHS e SLSQP.
    """

    validar_metricas_otimizacao(
        highs["metricas_otimizacao"],
        backend_esperado="highs"
    )

    validar_metricas_otimizacao(
        slsqp["metricas_otimizacao"],
        backend_esperado="slsqp"
    )

    resumos = comparar_resumos(highs, slsqp)

    resultados_diarios = comparar_resultados_diarios(
        highs, slsqp
    )

    custos_baias = comparar_custos_por_baia(
        highs, slsqp
    )

    dietas = comparar_dietas(highs, slsqp)

    ingredientes = resumir_diferencas_por_ingrediente(
        dietas
    )

    balanco = comparar_balanco_nutricional(
        highs, slsqp
    )

    avaliacao = comparar_avaliacao_nutricional(
        highs, slsqp
    )

    validacao = comparar_validacao_nutricional(
        highs, slsqp
    )

    desempenho_baias = comparar_desempenho_por_baia(
    highs, slsqp
    )

    return {
        "resumos": resumos,
        "resultados_diarios": resultados_diarios,
        "custos_baias": custos_baias,
        "dietas": dietas,
        "ingredientes": ingredientes,
        "balanco": balanco,
        "avaliacao": avaliacao,
        "validacao": validacao,
        "desempenho_baias": desempenho_baias,
    }

def calcular_speedup_otimizacao(
    highs: dict[str, pd.DataFrame],
    slsqp: dict[str, pd.DataFrame]
) -> float:
    """
    Calcula o speedup considerando o tempo acumulado
    de todas as tentativas de otimização.
    """

    tempo_highs = (
        highs["metricas_otimizacao"]
        ["tempo_otimizacao"].sum()
    )

    tempo_slsqp = (
        slsqp["metricas_otimizacao"]
        ["tempo_otimizacao"].sum()
    )

    if tempo_highs <= 0:
        raise ValueError(
            "Tempo de otimização do HiGHS inválido."
        )

    return float(tempo_slsqp / tempo_highs)

if __name__ == "__main__":

    pasta_resultados = Path("output/CSVs")

    caminho_json = Path(
        "input/data/feed/experiment_nrc_feed.json"
    )

    csv_highs = max(
        pasta_resultados.glob("experiment_nrc_highs*.csv"),
        key=lambda arquivo: arquivo.stat().st_mtime
    )

    csv_slsqp = max(
        pasta_resultados.glob("experiment_nrc_slsqp*.csv"),
        key=lambda arquivo: arquivo.stat().st_mtime
    )

    # Extração dos resultados.
    highs = extrair_simulacao(csv_highs, caminho_json)
    slsqp = extrair_simulacao(csv_slsqp, caminho_json)

    # Comparação completa.
    comparacoes = comparar_simulacoes(highs, slsqp)

    print("\n--- COMPARAÇÕES GERADAS ---")

    for nome, dataframe in comparacoes.items():
        print(f"{nome}: {dataframe.shape}")

    print("\n--- RESUMO COMPARATIVO ---")

    print(
        comparacoes["resumos"].to_string(
            index=False,
            float_format=lambda valor: f"{valor:.4f}"
        )
    )

    print("\n--- VALIDAÇÃO NUTRICIONAL ---")

    print(
        comparacoes["validacao"].to_string(
            index=False
        )
    )

    print("\n--- DESEMPENHO COMPUTACIONAL POR BAIA ---")

    colunas = [
        "categoria",
        "total_tentativas_highs",
        "total_tentativas_slsqp",
        "tempo_otimizacao_s_highs",
        "tempo_otimizacao_s_slsqp",
        "speedup",
    ]

    print(
        comparacoes["desempenho_baias"][colunas]
        .to_string(
            index=False,
            float_format=lambda valor: f"{valor:.6f}"
        )
    )

    speedup = calcular_speedup_otimizacao(
        highs, slsqp
    )

    print(
        f"\nSpeedup geral da otimização: "
        f"{speedup:.6f}x"
    )