from unittest.mock import patch

from experimentos.executar_simulacao import (
    executar_experimento,
    executar_otimizador,
)


def executar_com_falha_controlada(
    otimizador: str,
) -> dict:
    """
    Simula uma falha no HiGHS e permite
    a execução normal do SLSQP.
    """

    if otimizador == "highs":

        raise RuntimeError(
            "Falha controlada para teste do executor."
        )

    # Executa normalmente o outro método.
    return executar_otimizador(otimizador)


if __name__ == "__main__":

    # Substitui temporariamente a função de execução.
    with patch(
        "experimentos.executar_simulacao.executar_otimizador",
        side_effect=executar_com_falha_controlada,
    ):

        resultados = executar_experimento(
            dias=1,
        )

    print("\n--- RESULTADOS DO TESTE ---")

    for metodo, resultado in resultados.items():

        print(f"\nMétodo: {metodo.upper()}")

        print(f"Estado: {resultado['estado']}")

        print(
            f"Dias obtidos: "
            f"{resultado['dias_obtidos']}"
        )

        print(f"Erro: {resultado['erro']}")

    # Valida automaticamente o comportamento.
    assert resultados["highs"]["estado"] == "falha"

    assert resultados["slsqp"]["estado"] == "concluida"

    assert resultados["slsqp"]["dias_obtidos"] == 1

    assert resultados["slsqp"]["simulacao"] is not None

    print("\nTESTE APROVADO!")