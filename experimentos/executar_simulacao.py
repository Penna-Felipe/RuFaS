import json
import subprocess
import sys
from copy import deepcopy

from pathlib import Path
from datetime import datetime, timedelta
from time import perf_counter
from experimentos.extrair_resultados import (
    extrair_simulacao
)
from experimentos.comparar_otimizadores import (
    comparar_simulacoes,
    calcular_speedup_otimizacao
)

from experimentos.exportar_resultados import (
    exportar_comparacoes,
    exportar_metadados,
)

CONFIGURACOES_OTIMIZADORES = {
    "highs": {
        "metadata": Path(
            "input/experiment_nrc_task_manager_metadata.json"
        ),
        "output": Path(
            "output/experiment_nrc_highs"
        ),
        "prefixo": "experiment_nrc_highs",
    },

    "slsqp": {
        "metadata": Path(
            "input/experiment_nrc_slsqp_task_manager_metadata.json"
        ),
        "output": Path(
            "output/experiment_nrc_slsqp"
        ),
        "prefixo": "experiment_nrc_slsqp",
    },
}

def configurar_duracao(
    caminho_config: str | Path,
    dias: int
) -> None:
    """
    Configura a duração da simulação no arquivo JSON.

    Preserva a data inicial e modifica somente
    a data final da simulação.
    """

    # Valida a quantidade de dias.
    if type(dias) is not int or dias < 1:
        raise ValueError(
            "A quantidade de dias deve ser um inteiro positivo."
        )

    caminho_config = Path(caminho_config)

    # Carrega as configurações existentes.
    with caminho_config.open("r", encoding="utf-8") as arquivo:
        config = json.load(arquivo)

    # Converte a data inicial do RuFaS para datetime.
    data_inicial = datetime.strptime(
        config["start_date"],
        "%Y:%j"
    )

    # Calcula a data final considerando datas inclusivas.
    data_final = data_inicial + timedelta(
        days=dias - 1
    )

    # Converte novamente para o formato do RuFaS.
    config["end_date"] = (
        f"{data_final.year}:"
        f"{data_final.timetuple().tm_yday}"
    )

    # Salva as configurações atualizadas.
    with caminho_config.open("w", encoding="utf-8") as arquivo:
        json.dump(
            config,
            arquivo,
            indent=4,
            ensure_ascii=False
        )

def executar_rufas(
    caminho_metadata: str | Path,
    caminho_output: str | Path
) -> float:
    """
    Executa uma simulação do RuFaS e mede
    seu tempo total de execução.

    Retorno:
        Tempo de execução em segundos.
    """

    caminho_metadata = Path(caminho_metadata)
    caminho_output = Path(caminho_output)

    # Verifica se o arquivo de configuração existe.
    if not caminho_metadata.is_file():
        raise FileNotFoundError(
            f"Metadata não encontrada: {caminho_metadata}"
        )

    # Monta o comando de execução.
    comando = [
        sys.executable,
        "main.py",
        "-p", str(caminho_metadata),
        "-o", str(caminho_output),
        "-g",
        "-v", "errors",
    ]

    # Registra o instante inicial.
    inicio = perf_counter()

    # Executa o RuFaS e aguarda sua conclusão.
    subprocess.run(
        comando,
        check=True
    )

    # Registra o instante final.
    fim = perf_counter()

    return fim - inicio

def listar_csvs(prefixo: str) -> set[Path]:
    """
    Retorna os arquivos CSV existentes para
    determinado cenário experimental.
    """

    pasta_csvs = Path("output/CSVs")

    return {
        arquivo
        for arquivo in pasta_csvs.glob(
            f"{prefixo}_saved_variables_csv_all_variables*.csv"
        )
        if arquivo.is_file()
    }

def executar_otimizador(
    otimizador: str
) -> dict[str, str | Path | float]:
    """
    Executa o RuFaS utilizando o otimizador selecionado.

    Retorna:
        Nome do otimizador, caminho do CSV gerado
        e tempo total de execução.
    """

    otimizador = otimizador.strip().lower()

    # Verifica se o método é suportado.
    if otimizador not in CONFIGURACOES_OTIMIZADORES:
        raise ValueError(
            f"Otimizador não suportado: {otimizador}"
        )

    config = CONFIGURACOES_OTIMIZADORES[otimizador]

    # Identifica os arquivos anteriores.
    csvs_anteriores = listar_csvs(config["prefixo"])

    # Executa a simulação e mede o tempo.
    tempo = executar_rufas(
        config["metadata"],
        config["output"]
    )

    # Identifica os arquivos após a execução.
    csvs_atuais = listar_csvs(config["prefixo"])

    # Obtém somente os arquivos novos.
    novos_csvs = csvs_atuais - csvs_anteriores

    if not novos_csvs:
        raise RuntimeError(
            f"Nenhum novo CSV gerado pelo {otimizador}."
        )

    if len(novos_csvs) != 1:
        raise RuntimeError(
            f"Mais de um novo CSV gerado pelo {otimizador}."
        )

    caminho_csv = novos_csvs.pop()

    return {
        "otimizador": otimizador,
        "caminho_csv": caminho_csv,
        "tempo_total": tempo,
    }

CAMINHO_CONFIG_NRC = Path(
    "input/data/config/experiment_nrc_config.json"
)

CAMINHO_ALIMENTOS_NRC = Path(
    "input/data/feed/experiment_nrc_feed.json"
)

def configurar_alimentos(
    caminho_alimentos: str | Path,
    configuracao: dict,
) -> None:
    """
    Escreve a configuração alimentar personalizada
    no arquivo JSON utilizado pelo RuFaS.
    """

    caminho_alimentos = Path(caminho_alimentos)

    # Salva a configuração personalizada.
    with caminho_alimentos.open(
        "w",
        encoding="utf-8",
    ) as arquivo:

        json.dump(
            configuracao,
            arquivo,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        )

def executar_experimento(
    dias: int,
    configuracao_alimentos: dict | None = None,
) -> dict:
    """
    Executa os dois otimizadores sob as mesmas
    condições experimentais.

    Permite utilizar a configuração alimentar
    padrão ou uma configuração personalizada.

    Retorna os resultados extraídos, os tempos
    de execução e a configuração alimentar utilizada.
    """

    # Preserva os arquivos originais.
    config_original = (
        CAMINHO_CONFIG_NRC.read_bytes()
    )

    alimentos_original = (
        CAMINHO_ALIMENTOS_NRC.read_bytes()
    )

    # Define a configuração alimentar da simulação.
    if configuracao_alimentos is None:

        configuracao_utilizada = json.loads(
            alimentos_original.decode("utf-8")
        )

    else:

        configuracao_utilizada = deepcopy(
            configuracao_alimentos
        )

    resultados = {}

    try:

        # Configura a duração da simulação.
        configurar_duracao(
            CAMINHO_CONFIG_NRC,
            dias,
        )

        # Aplica a configuração alimentar.
        configurar_alimentos(
            CAMINHO_ALIMENTOS_NRC,
            configuracao_utilizada,
        )

        # Executa os dois otimizadores.
        for otimizador in ["highs", "slsqp"]:

            print(
                f"\n--- EXECUTANDO {otimizador.upper()} ---",
                flush=True,
            )

            execucao = executar_otimizador(
                otimizador
            )

            # Extrai os resultados utilizando
            # os preços da configuração personalizada.
            simulacao = extrair_simulacao(
                execucao["caminho_csv"],
                CAMINHO_ALIMENTOS_NRC,
            )

            # Confirma a quantidade de dias simulados.
            dias_obtidos = (
                simulacao["producao"]["dia"].nunique()
            )

            if dias_obtidos != dias:

                raise RuntimeError(
                    f"{otimizador}: esperados {dias} dias, "
                    f"obtidos {dias_obtidos}."
                )

            resultados[otimizador] = {
                "execucao": execucao,
                "simulacao": simulacao,
                "configuracao_alimentos": deepcopy(
                    configuracao_utilizada
                ),
            }

    finally:

        # Restaura os arquivos originais.
        try:

            CAMINHO_CONFIG_NRC.write_bytes(
                config_original
            )

        finally:

            CAMINHO_ALIMENTOS_NRC.write_bytes(
                alimentos_original
            )

    return resultados

if __name__ == "__main__":

    dias = int(input("Quantidade de dias: "))

    resultados = executar_experimento(dias)

    highs = resultados["highs"]["simulacao"]
    slsqp = resultados["slsqp"]["simulacao"]

    comparacoes = comparar_simulacoes(highs, slsqp)

    print("\n--- RESUMO COMPARATIVO ---")

    print(
        comparacoes["resumos"].to_string(
            index=False,
            float_format=lambda valor: f"{valor:.4f}"
        )
    )

    tempo_highs = (
        resultados["highs"]["execucao"]["tempo_total"]
    )

    tempo_slsqp = (
        resultados["slsqp"]["execucao"]["tempo_total"]
    )

    print("\n--- DESEMPENHO COMPUTACIONAL ---")

    print(f"HiGHS: {tempo_highs:.4f} segundos")
    print(f"SLSQP: {tempo_slsqp:.4f} segundos")

    print(
        f"Speedup: {tempo_slsqp / tempo_highs:.4f}x"
    )

        # Calcula o speedup exclusivo da otimização.
    speedup_otimizacao = calcular_speedup_otimizacao(
        highs, slsqp
    )

    print(
        f"Speedup exclusivo da otimizacao: "
        f"{speedup_otimizacao:.6f}x"
    )

    # Exporta os resultados comparativos.
    pasta_resultados = exportar_comparacoes(
        comparacoes,
        dias
    )

    print("\n--- RESULTADOS EXPORTADOS ---")
    print(f"Pasta: {pasta_resultados}")
    metadados = {
        "data_execucao": datetime.now().isoformat(),
        "dias_simulados": dias,
        "padrao_nutricional": "NRC",

        "highs": {
            "csv_origem": str(
                resultados["highs"]["execucao"]["caminho_csv"]
            ),

            "tempo_simulacao_s": tempo_highs,

            "tempo_otimizacao_s": float(
                highs["metricas_otimizacao"]
                ["tempo_otimizacao"].sum()
            ),
        },

        "slsqp": {
            "csv_origem": str(
                resultados["slsqp"]["execucao"]["caminho_csv"]
            ),

            "tempo_simulacao_s": tempo_slsqp,

            "tempo_otimizacao_s": float(
                slsqp["metricas_otimizacao"]
                ["tempo_otimizacao"].sum()
            ),
        },

        "speedup_simulacao": tempo_slsqp / tempo_highs,

        "speedup_otimizacao": speedup_otimizacao,
    }

    exportar_metadados(
        pasta_resultados,
        metadados
    )