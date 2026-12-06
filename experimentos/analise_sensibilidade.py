import math
import json
from pathlib import Path
from typing import Callable

from experimentos.executar_simulacao import executar_experimento

import pandas as pd

from experimentos.extrair_resultados import (
    gerar_resumo_simulacao,
)

from copy import deepcopy

def gerar_cenarios_preco(
    preco_base: float,
    variacao_percentual: int = 30,
    incremento_percentual: int = 10,
) -> list[dict]:
    """
    Gera cenários de variação do preço de um ingrediente.

    Parâmetros:
        preco_base: Preço original por kg de matéria seca.
        variacao_percentual: Variação máxima para mais e para menos.
        incremento_percentual: Intervalo entre os cenários.

    Retorna:
        Lista de cenários contendo a variação percentual
        e o novo preço do ingrediente.
    """

    # Valida os parâmetros recebidos.
    if not math.isfinite(preco_base) or preco_base <= 0:
        raise ValueError("O preço base deve ser positivo e finito.")

    if not 0 < variacao_percentual <= 100:
        raise ValueError("A variação deve estar entre 0 e 100%.")

    if incremento_percentual <= 0:
        raise ValueError("O incremento deve ser positivo.")

    if incremento_percentual > variacao_percentual:
        raise ValueError(
            "O incremento não pode ser maior que a variação."
        )

    # Gera as variações positivas.
    variacoes_positivas = set(
        range(
            incremento_percentual,
            variacao_percentual + 1,
            incremento_percentual,
        )
    )

    # Garante a inclusão do limite máximo.
    variacoes_positivas.add(variacao_percentual)

    # Gera cenários negativos, positivos e o cenário original.
    variacoes = sorted(
        {-valor for valor in variacoes_positivas}
        | {0}
        | variacoes_positivas
    )

    cenarios = []

    for variacao in variacoes:

        novo_preco = preco_base * (1 + variacao / 100)

        cenarios.append({
            "variacao_percentual": variacao,
            "preco_base": preco_base,
            "preco_cenario": round(novo_preco, 8),
        })

    return cenarios

def alterar_preco_ingrediente(
    configuracao: dict,
    id_alimento: int,
    novo_preco: float,
) -> dict:
    """
    Cria uma cópia da configuração alimentar,
    alterando somente o preço do ingrediente selecionado.

    Parâmetros:
        configuracao: Configuração alimentar original.
        id_alimento: Identificador do alimento no RuFaS.
        novo_preco: Novo preço por kg de matéria seca.

    Retorna:
        Nova configuração alimentar.
    """

    # Valida o novo preço.
    if not math.isfinite(novo_preco) or novo_preco < 0:
        raise ValueError(
            "O preço deve ser finito e não negativo."
        )

    # Preserva a configuração original.
    nova_configuracao = deepcopy(configuracao)

    # Localiza o ingrediente pelo identificador do RuFaS.
    alimentos_encontrados = [
        alimento
        for alimento in nova_configuracao["feeds"]
        if alimento["feed_type"] == id_alimento
    ]

    if len(alimentos_encontrados) != 1:
        raise ValueError(
            f"Ingrediente {id_alimento} inexistente ou duplicado."
        )

    # Altera somente o preço do ingrediente selecionado.
    alimentos_encontrados[0]["purchased_feed_cost"] = novo_preco

    return nova_configuracao

def executar_analise_sensibilidade(
    configuracao: dict,
    id_alimento: int,
    dias: int,
    variacao_percentual: int = 30,
    incremento_percentual: int = 10,
    callback_progresso: Callable[[str, int], None] | None = None,
) -> list[dict]:
    """
    Executa uma análise de sensibilidade ao preço
    de um ingrediente utilizando HiGHS e SLSQP.

    Cada cenário possui uma configuração independente,
    preservando os demais parâmetros da simulação.

    Retorna:
        Lista de cenários com seus respectivos
        resultados de simulação.
    """

    # Localiza o ingrediente selecionado.
    alimentos = [
        alimento
        for alimento in configuracao["feeds"]
        if alimento["feed_type"] == id_alimento
    ]

    if len(alimentos) != 1:
        raise ValueError(
            f"Ingrediente {id_alimento} inexistente ou duplicado."
        )

    # Obtém o preço de referência.
    preco_base = alimentos[0]["purchased_feed_cost"]

    # Gera os cenários de variação.
    cenarios = gerar_cenarios_preco(
        preco_base=preco_base,
        variacao_percentual=variacao_percentual,
        incremento_percentual=incremento_percentual,
    )

    resultados_analise = []

    # Executa cada cenário individualmente.
    for numero, cenario in enumerate(cenarios, start=1):

        print(
            f"\nCenário {numero}/{len(cenarios)} | "
            f"Variação: {cenario['variacao_percentual']:+d}% | "
            f"Preço: {cenario['preco_cenario']:.4f}"
        )

        # Cria uma configuração independente.
        configuracao_cenario = alterar_preco_ingrediente(
            configuracao=configuracao,
            id_alimento=id_alimento,
            novo_preco=cenario["preco_cenario"],
        )

        # Converte o progresso individual do cenário
        # em progresso global da análise.
        def atualizar_progresso_cenario(
            mensagem: str,
            progresso: int,
        ) -> None:

            progresso_global = int(
                ((numero - 1) + progresso / 100)
                / len(cenarios) * 100
            )

            if callback_progresso is not None:

                callback_progresso(
                    f"Cenário {numero}/{len(cenarios)} — "
                    f"{mensagem}",
                    progresso_global,
                )


        # Executa os dois métodos.
        resultados = executar_experimento(
            dias=dias,
            configuracao_alimentos=configuracao_cenario,
            callback_progresso=atualizar_progresso_cenario,
        )

        # Armazena os parâmetros e resultados do cenário.
        resultados_analise.append({
            "id_alimento": id_alimento,
            "variacao_percentual": cenario["variacao_percentual"],
            "preco_base": preco_base,
            "preco_cenario": cenario["preco_cenario"],
            "dias_solicitados": dias,
            "resultados": resultados,
        })

    if callback_progresso is not None:

        callback_progresso(
            "Todos os cenários foram processados.",
            100,
        )

    return resultados_analise

def consolidar_resultados_sensibilidade(
    resultados_analise: list[dict],
) -> pd.DataFrame:
    """
    Consolida os indicadores econômicos, produtivos,
    nutricionais e computacionais de cada cenário.

    Cada linha representa um cenário de preço
    executado por um otimizador.
    """

    registros = []

    for cenario in resultados_analise:

        for metodo, resultado in cenario["resultados"].items():

            # Informações gerais do cenário.
            registro = {
                "id_alimento": cenario["id_alimento"],
                "variacao_percentual": cenario["variacao_percentual"],
                "preco_base": cenario["preco_base"],
                "preco_cenario": cenario["preco_cenario"],
                "metodo": metodo,
                "estado": resultado["estado"],
                "dias_solicitados": cenario["dias_solicitados"],
                "dias_obtidos": resultado["dias_obtidos"],
                "erro": resultado["erro"],
            }

            # Obtém os resultados extraídos da simulação.
            simulacao = resultado["simulacao"]

            if (
                resultado["estado"] in ("concluida", "parcial")
                and simulacao is not None
            ):

                # Reutiliza os indicadores existentes.
                resumo = gerar_resumo_simulacao(simulacao)

                registro.update(resumo)

                # Identifica o consumo do ingrediente analisado.
                dietas = simulacao["dietas"]

                ingrediente = dietas[
                    dietas["id_alimento"] == cenario["id_alimento"]
                ]

                # Consumo acumulado do ingrediente pelo rebanho.
                registro["consumo_ingrediente_kg_ms"] = float(
                    ingrediente["kg_ms_baia"].sum()
                )

                # Consumo médio diário do ingrediente.
                registro["consumo_ingrediente_medio_diario"] = (
                    registro["consumo_ingrediente_kg_ms"]
                    / resultado["dias_obtidos"]
                )

            # Registra o tempo total da execução.
            execucao = resultado["execucao"]

            if execucao is not None:
                registro["tempo_total_execucao_s"] = (
                    execucao["tempo_total"]
                )

            registros.append(registro)

    return pd.DataFrame(registros)

def calcular_indicadores_sensibilidade(
    tabela: pd.DataFrame,
) -> pd.DataFrame:
    """
    Calcula as variações percentuais e os coeficientes
    de sensibilidade em relação ao cenário de referência.

    Cada otimizador é comparado com seu próprio
    cenário de variação de preço igual a zero.
    """

    dados = tabela.copy()

    # Indicadores que serão analisados.
    indicadores = [
        "custo_total",
        "leite_total_kg",
        "custo_por_kg_leite",
        "consumo_ingrediente_kg_ms",
    ]

    # Cria as colunas de resultados.
    for indicador in indicadores:

        dados[f"variacao_{indicador}_pct"] = float("nan")
        dados[f"sensibilidade_{indicador}"] = float("nan")

    # Compara cada ingrediente e método separadamente.
    grupos = dados.groupby(["id_alimento", "metodo"])

    for _, grupo in grupos:

        # Localiza o cenário de referência.
        referencia = grupo[
            (grupo["variacao_percentual"] == 0)
            & (grupo["estado"] == "concluida")
            & (grupo["dias_obtidos"] == grupo["dias_solicitados"])
        ]

        # Sem referência válida, não calcula a sensibilidade.
        if len(referencia) != 1:
            continue

        referencia = referencia.iloc[0]

        for indice, cenario in grupo.iterrows():

            # Evita comparar simulações incompletas.
            if cenario["estado"] != "concluida":
                continue

            if (
                cenario["dias_obtidos"]
                != referencia["dias_obtidos"]
            ):
                continue

            if (
                cenario["dias_obtidos"]
                != cenario["dias_solicitados"]
            ):
                continue

            variacao_preco = cenario["variacao_percentual"]

            for indicador in indicadores:

                valor_base = referencia.get(indicador)
                valor_atual = cenario.get(indicador)

                # Evita cálculos com valores ausentes ou inválidos.
                if pd.isna(valor_base) or pd.isna(valor_atual):
                    continue

                if not math.isfinite(valor_base):
                    continue

                if not math.isfinite(valor_atual):
                    continue

                # Evita divisão por zero.
                if valor_base == 0:
                    continue

                # Calcula a variação percentual do indicador.
                variacao_indicador = (
                    (valor_atual - valor_base)
                    / valor_base
                ) * 100

                dados.at[
                    indice,
                    f"variacao_{indicador}_pct"
                ] = variacao_indicador

                # O cenário original possui variação de preço zero.
                # Nesse caso, a elasticidade fica indefinida.
                if variacao_preco != 0:

                    sensibilidade = (
                        variacao_indicador / variacao_preco
                    )

                    dados.at[
                        indice,
                        f"sensibilidade_{indicador}"
                    ] = sensibilidade

    return dados

def consolidar_dietas_sensibilidade(
    resultados_analise: list[dict],
) -> pd.DataFrame:
    """
    Consolida a composição e os custos das dietas
    obtidas em cada cenário de sensibilidade.

    Preserva a identificação do dia, da baia,
    da categoria animal e do ingrediente.
    """

    tabelas = []

    for cenario in resultados_analise:

        for metodo, resultado in cenario["resultados"].items():

            simulacao = resultado["simulacao"]

            # Ignora simulações sem resultados utilizáveis.
            if (
                resultado["estado"] not in ("concluida", "parcial")
                or simulacao is None
            ):
                continue

            # Obtém a composição das dietas com seus custos.
            dietas = simulacao["custos"].copy()

            # Identifica o cenário correspondente.
            dietas["id_alimento_analisado"] = cenario["id_alimento"]

            dietas["variacao_percentual"] = (
                cenario["variacao_percentual"]
            )

            dietas["preco_cenario"] = cenario["preco_cenario"]

            dietas["metodo"] = metodo

            dietas["estado"] = resultado["estado"]

            dietas["dias_solicitados"] = (
                cenario["dias_solicitados"]
            )

            dietas["dias_obtidos"] = resultado["dias_obtidos"]

            tabelas.append(dietas)

    # Trata a ausência de resultados válidos.
    if not tabelas:
        return pd.DataFrame()

    # Une todas as dietas em uma única tabela.
    return pd.concat(
        tabelas,
        ignore_index=True,
    )

if __name__ == "__main__":

    caminho = Path(
        "input/data/feed/experiment_nrc_feed.json"
    )

    with caminho.open("r", encoding="utf-8") as arquivo:
        configuracao = json.load(arquivo)

    # Preserva a configuração original para validação.
    configuracao_original = deepcopy(configuracao)

    # Preserva também o conteúdo original do arquivo.
    conteudo_original = caminho.read_bytes()

    # Executa três cenários de preço.
    resultados = executar_analise_sensibilidade(
        configuracao=configuracao,
        id_alimento=167,
        dias=1,
        variacao_percentual=80,
        incremento_percentual=20,
    )

    print("\nRESULTADOS DA ANÁLISE")
    print("=" * 60)

    for cenario in resultados:

        print(
            f"\nVariação: {cenario['variacao_percentual']:+d}% | "
            f"Preço: {cenario['preco_cenario']:.4f}"
        )

        for metodo, resultado in cenario["resultados"].items():

            print(
                f"  {metodo.upper()} | "
                f"Estado: {resultado['estado']} | "
                f"Dias obtidos: {resultado['dias_obtidos']}"
            )

    # Verifica a preservação das configurações.
    assert configuracao == configuracao_original
    assert caminho.read_bytes() == conteudo_original

    assert len(resultados) == 9

    print("\nConfiguração original preservada.")
    print("Teste finalizado.")

    # Consolida os resultados da análise.
    tabela = consolidar_resultados_sensibilidade(resultados)

    colunas = [
        "variacao_percentual",
        "metodo",
        "preco_cenario",
        "estado",
        "custo_total",
        "leite_total_kg",
        "custo_por_kg_leite",
        "consumo_ingrediente_kg_ms",
        "taxa_aprovacao",
        "tempo_otimizacao_s",
    ]

    # Seleciona somente as colunas disponíveis.
    colunas_disponiveis = [
        coluna
        for coluna in colunas
        if coluna in tabela.columns
    ]

    print("\nRESUMO DA ANÁLISE DE SENSIBILIDADE")
    print("=" * 80)

    print(
        tabela[colunas_disponiveis]
        .round(4)
        .to_string(index=False)
    )

    assert len(tabela) == 18

    print("\nConsolidação finalizada.")

    # Calcula os indicadores de sensibilidade.
    tabela_sensibilidade = calcular_indicadores_sensibilidade(
        tabela
    )

    colunas_sensibilidade = [
        "variacao_percentual",
        "metodo",
        "variacao_custo_total_pct",
        "sensibilidade_custo_total",
        "sensibilidade_leite_total_kg",
        "sensibilidade_consumo_ingrediente_kg_ms",
    ]

    print("\nINDICADORES DE SENSIBILIDADE")
    print("=" * 80)

    print(
        tabela_sensibilidade[colunas_sensibilidade]
        .round(4)
        .to_string(index=False)
    )

    dietas_sensibilidade = consolidar_dietas_sensibilidade(
        resultados
    )

    # Seleciona somente as vacas em lactação.
    dietas_lactacao = dietas_sensibilidade[
        dietas_sensibilidade["categoria"] == "LAC_COW"
    ]

    colunas_dietas = [
        "variacao_percentual",
        "metodo",
        "id_baia",
        "id_alimento",
        "kg_ms_animal",
        "preco_kg_ms",
        "custo_animal",
    ]

    print("\nCOMPOSIÇÃO DAS DIETAS DE LACTAÇÃO")
    print("=" * 80)

    print(
        dietas_lactacao[colunas_dietas]
        .round(4)
        .to_string(index=False)
    )

    print(
        f"\nTotal de registros: {len(dietas_sensibilidade)}"
    )
        # Cria a pasta de resultados da análise.
    pasta_saida = Path("output/analise_sensibilidade")

    pasta_saida.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Exporta os indicadores gerais e de sensibilidade.
    tabela_sensibilidade.to_csv(
        pasta_saida / "indicadores.csv",
        index=False,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
    )

    # Exporta a composição completa das dietas.
    dietas_sensibilidade.to_csv(
        pasta_saida / "dietas.csv",
        index=False,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
    )

    print(f"\nResultados exportados para: {pasta_saida}")