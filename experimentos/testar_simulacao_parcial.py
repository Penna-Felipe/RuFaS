from unittest.mock import patch

import pandas as pd

from experimentos.executar_simulacao import (
    executar_experimento,
    executar_otimizador,
    extrair_simulacao,
)

from experimentos.comparar_otimizadores import (
    comparar_simulacoes,
    calcular_speedup_otimizacao,
)

def extrair_com_resultado_parcial(
    caminho_csv,
    caminho_alimentos,
) -> dict:
    """
    Simula resultados parciais do HiGHS,
    preservando os resultados completos do SLSQP.
    """

    # Extrai normalmente os resultados.
    simulacao = extrair_simulacao(
        caminho_csv,
        caminho_alimentos,
    )

    # Simula a disponibilidade de apenas
    # um dia de resultados para o HiGHS.
    if "experiment_nrc_highs" in str(caminho_csv):

        for chave, dados in simulacao.items():

            if (
                isinstance(dados, pd.DataFrame)
                and "dia" in dados.columns
            ):

                simulacao[chave] = dados[
                    dados["dia"] == 0
                ].copy()

    return simulacao


if __name__ == "__main__":

    # Substitui temporariamente a extração.
    with patch(
        "experimentos.executar_simulacao.extrair_simulacao",
        side_effect=extrair_com_resultado_parcial,
    ):

        resultados = executar_experimento(
            dias=3,
        )

    print("\n--- RESULTADOS DO TESTE ---")

    for metodo, resultado in resultados.items():

        print(f"\nMétodo: {metodo.upper()}")

        print(f"Estado: {resultado['estado']}")

        print(
            f"Dias obtidos: "
            f"{resultado['dias_obtidos']}"
        )

        print(
            f"Dias solicitados: "
            f"{resultado['dias_solicitados']}"
        )

        print(f"Erro: {resultado['erro']}")

    # Verifica os resultados do HiGHS.
    assert resultados["highs"]["estado"] == "parcial"

    assert resultados["highs"]["dias_obtidos"] == 1

    assert resultados["highs"]["simulacao"] is not None

    # Verifica os resultados do SLSQP.
    assert resultados["slsqp"]["estado"] == "concluida"

    assert resultados["slsqp"]["dias_obtidos"] == 3

    assert resultados["slsqp"]["simulacao"] is not None

    print("\nTESTE DE SIMULAÇÃO PARCIAL APROVADO!")

        # Recupera os resultados individuais.
    highs = resultados["highs"]["simulacao"]
    slsqp = resultados["slsqp"]["simulacao"]

    # Realiza a comparação dos dias em comum.
    comparacoes = comparar_simulacoes(
        highs,
        slsqp,
    )

    print("\n--- COBERTURA DA COMPARAÇÃO ---")

    print(
        comparacoes["cobertura"].to_string(
            index=False
        )
    )

    print("\n--- RESUMO COMPARATIVO ---")

    print(
        comparacoes["resumos"].to_string(
            index=False
        )
    )

    # Confirma que somente o primeiro dia
    # foi utilizado na comparação.
    assert comparacoes[
        "resultados_diarios"
    ]["dia"].tolist() == [0]

    resumo = comparacoes["resumos"].set_index(
        "indicador"
    )

    assert resumo.loc["dias_simulados", "highs"] == 1

    assert resumo.loc["dias_simulados", "slsqp"] == 1

    # Confirma os custos do período comparável.
    for metodo, simulacao in [
        ("highs", highs),
        ("slsqp", slsqp),
    ]:

        custos = simulacao["custos_rebanho"]

        custo_esperado = custos.loc[
            custos["dia"] == 0,
            "custo_rebanho",
        ].sum()

        assert abs(
            resumo.loc["custo_total", metodo]
            - custo_esperado
        ) < 1e-6

    # Confirma que os resultados originais
    # não foram modificados.
    assert highs["producao"]["dia"].nunique() == 1

    assert slsqp["producao"]["dia"].nunique() == 3

    # Calcula o speedup do período comum.
    speedup = calcular_speedup_otimizacao(
        highs,
        slsqp,
    )

    print(f"\nSpeedup comparável: {speedup:.6f}x")

    print("\nTESTE DE COMPARAÇÃO PARCIAL APROVADO!")