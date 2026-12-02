from pathlib import Path
from datetime import datetime

import pandas as pd
import json

def exportar_comparacoes(
    comparacoes: dict[str, pd.DataFrame],
    dias: int,
    pasta_base: str | Path = "output/experimentos"
) -> Path:
    """
    Exporta os DataFrames comparativos para arquivos CSV.

    Cada experimento possui uma pasta independente.

    Retorna:
        Caminho da pasta criada.
    """

    pasta_base = Path(pasta_base)

    # Identifica a execução pela data e pelo horário.
    identificador = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S_%f"
    )

    # Cria uma pasta exclusiva para o experimento.
    pasta_experimento = (
        pasta_base
        / f"nrc_{dias}_dias_{identificador}"
    )

    pasta_experimento.mkdir(
        parents=True,
        exist_ok=False
    )

    # Exporta todos os DataFrames comparativos.
    for nome, dataframe in comparacoes.items():

        caminho_csv = pasta_experimento / f"{nome}.csv"

        dataframe.to_csv(
            caminho_csv,
            index=False,
            encoding="utf-8-sig",
            sep=";",
            decimal=","
        )

    return pasta_experimento

def exportar_metadados(
    pasta_experimento: str | Path,
    metadados: dict
) -> Path:
    """
    Exporta as informações sobre a execução
    do experimento para um arquivo JSON.
    """

    caminho = (
        Path(pasta_experimento) / "metadados.json"
    )

    with caminho.open("w", encoding="utf-8") as arquivo:

        json.dump(
            metadados,
            arquivo,
            indent=4,
            ensure_ascii=False
        )

    return caminho