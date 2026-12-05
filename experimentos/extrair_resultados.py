import json
import pandas as pd
from pathlib import Path
import re
import numpy as np

def carregar_resultados(caminho_csv: str | Path) -> pd.DataFrame:
    """
    Carrega o CSV de resultados gerado pelo RuFaS.

    Parâmetros:
        caminho_csv: Caminho do arquivo de resultados.

    Retorno:
        DataFrame contendo os resultados da simulação.
    """

    caminho_csv = Path(caminho_csv)

    if not caminho_csv.is_file():
        raise FileNotFoundError(
            f"Arquivo de resultados não encontrado: {caminho_csv}"
        )

    return pd.read_csv(caminho_csv, low_memory=False)

def carregar_precos(caminho_json: str | Path) -> dict[int, float]:
    """
    Carrega os preços dos ingredientes do cenário experimental.

    Retorno:
        Dicionário contendo o ID e o preço de cada ingrediente.
    """

    caminho_json = Path(caminho_json)

    if not caminho_json.is_file():
        raise FileNotFoundError(
            f"Arquivo de alimentos não encontrado: {caminho_json}"
        )

    with caminho_json.open("r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    precos = {
        alimento["feed_type"]: alimento["purchased_feed_cost"]
        for alimento in dados["feeds"]
    }

    return precos

def extrair_producao_leite(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai a produção diária de leite do rebanho.

    Retorno:
        DataFrame contendo o dia e a produção de leite em kg.
    """

    coluna_dia = (
        "AnimalModuleReporter.report_herd_statistics_data."
        "simulation_day (day)"
    )

    coluna_leite = (
        "AnimalModuleReporter.report_herd_statistics_data."
        "daily_milk_production (kg/day)"
    )

    # Seleciona somente as colunas necessárias.
    producao = resultados[
        [coluna_dia, coluna_leite]
    ].copy()

    # Remove registros sem informações diárias.
    producao = producao.dropna()

    # Simplifica os nomes das colunas.
    producao = producao.rename(
        columns={
            coluna_dia: "dia",
            coluna_leite: "leite_kg",
        }
    )

    # Converte o dia para inteiro.
    producao["dia"] = producao["dia"].astype(int)

    return producao.reset_index(drop=True)

def identificar_baias(resultados: pd.DataFrame) -> dict[int, str]:
    """
    Identifica automaticamente as baias presentes
    nos resultados da simulação.

    Retorno:
        Dicionário contendo o ID e a categoria de cada baia.
    """

    padrao = (
        r"AnimalModuleReporter\.report_daily_pen_total\."
        r"number_of_animals_in_pen_(\d+)_(\w+) \(animals\)"
    )

    baias = {}

    for coluna in resultados.columns:

        correspondencia = re.fullmatch(padrao, coluna)

        if correspondencia:
            id_baia = int(correspondencia.group(1))
            categoria = correspondencia.group(2)

            baias[id_baia] = categoria

    if not baias:
        raise ValueError("Nenhuma baia encontrada nos resultados.")

    return dict(sorted(baias.items()))

def extrair_animais_por_baia(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai a quantidade diária de animais em cada baia.
    """

    baias = identificar_baias(resultados)
    producao = extrair_producao_leite(resultados)

    dias = producao["dia"].tolist()

    registros = []

    for id_baia, categoria in baias.items():

        coluna = (
            "AnimalModuleReporter.report_daily_pen_total."
            f"number_of_animals_in_pen_{id_baia}_{categoria} (animals)"
        )

        quantidades = resultados[coluna].dropna().tolist()

        # Verifica se existe um registro para cada dia.
        if len(quantidades) != len(dias):
            raise ValueError(
                f"Quantidade de registros incompatível "
                f"com os dias simulados na baia {id_baia}."
            )

        for dia, quantidade in zip(dias, quantidades):

            registros.append({
                "dia": dia,
                "id_baia": id_baia,
                "categoria": categoria,
                "numero_animais": int(quantidade),
            })

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia"])
        .reset_index(drop=True)
    )

def extrair_dietas(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai a composição diária das dietas por baia.

    As quantidades são expressas em matéria seca:

        kg_ms_animal: quantidade por animal.
        kg_ms_baia: quantidade total da baia.
    """

    baias = identificar_baias(resultados)
    producao = extrair_producao_leite(resultados)

    dias = producao["dia"].tolist()

    registros = []

    for id_baia, categoria in baias.items():

        prefixo = (
            "AnimalModuleReporter.report_ration_per_animal."
            f"ration_per_animal_for_{categoria}_PEN_{id_baia}."
        )

        padrao = re.escape(prefixo) + r"(\d+) \(kg\)"

        for coluna in resultados.columns:

            correspondencia = re.fullmatch(padrao, coluna)

            if correspondencia is None:
                continue

            id_alimento = int(correspondencia.group(1))

            # Coluna com a quantidade total do ingrediente.
            coluna_total = (
                "AnimalModuleReporter.report_daily_ration_per_pen."
                f"ration_daily_feed_totals_for_pen_"
                f"{id_baia}_{categoria}.{id_alimento} (kg)"
            )

            quantidades_individuais = (
                resultados[coluna].dropna().tolist()
            )

            quantidades_totais = (
                resultados[coluna_total].dropna().tolist()
            )

            if (
                len(quantidades_individuais) != len(dias)
                or len(quantidades_totais) != len(dias)
            ):
                raise ValueError(
                    f"Registros incompletos na baia {id_baia}, "
                    f"alimento {id_alimento}."
                )

            for dia, individual, total in zip(
                dias,
                quantidades_individuais,
                quantidades_totais,
            ):

                registros.append({
                    "dia": dia,
                    "id_baia": id_baia,
                    "categoria": categoria,
                    "id_alimento": id_alimento,
                    "kg_ms_animal": individual,
                    "kg_ms_baia": total,
                })

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia", "id_alimento"])
        .reset_index(drop=True)
    )

def calcular_custos(
    dietas: pd.DataFrame,
    precos: dict[int, float]
) -> pd.DataFrame:
    """
    Calcula o custo alimentar por ingrediente,
    por animal e por baia.

    Utiliza os preços de entrada do cenário experimental.
    """

    custos = dietas.copy()

    # Associa o preço ao ID de cada ingrediente.
    custos["preco_kg_ms"] = custos["id_alimento"].map(precos)

    # Verifica se existem ingredientes sem preço cadastrado.
    if custos["preco_kg_ms"].isna().any():

        alimentos_sem_preco = custos.loc[
            custos["preco_kg_ms"].isna(),
            "id_alimento"
        ].unique().tolist()

        raise ValueError(
            f"Ingredientes sem preço: {alimentos_sem_preco}"
        )

    # Calcula o custo do ingrediente por animal.
    custos["custo_animal"] = (
        custos["kg_ms_animal"] * custos["preco_kg_ms"]
    )

    # Calcula o custo total do ingrediente na baia.
    custos["custo_baia"] = (
        custos["kg_ms_baia"] * custos["preco_kg_ms"]
    )

    return custos

def resumir_custos_por_baia(
    custos: pd.DataFrame
) -> pd.DataFrame:
    """
    Agrupa os custos e as quantidades de matéria seca
    por dia e por baia.
    """

    resumo = (
        custos.groupby(
            ["dia", "id_baia", "categoria"],
            as_index=False
        )
        .agg(
            materia_seca_animal=("kg_ms_animal", "sum"),
            materia_seca_baia=("kg_ms_baia", "sum"),
            custo_animal=("custo_animal", "sum"),
            custo_baia=("custo_baia", "sum"),
        )
    )

    return resumo

def resumir_custos_por_rebanho(
    custos_baias: pd.DataFrame
) -> pd.DataFrame:
    """
    Calcula o custo alimentar e a quantidade total
    de matéria seca do rebanho em cada dia.
    """

    resumo = (
        custos_baias.groupby(
            "dia",
            as_index=False
        )
        .agg(
            materia_seca_rebanho=("materia_seca_baia", "sum"),
            custo_rebanho=("custo_baia", "sum"),
        )
    )

    return resumo

def extrair_exigencias_nutricionais(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai as exigências nutricionais médias diárias
    dos animais de cada baia.

    Mantém os nomes e unidades originais do RuFaS.
    """

    baias = identificar_baias(resultados)
    dias = extrair_producao_leite(resultados)["dia"].tolist()

    registros = []

    for id_baia, categoria in baias.items():

        prefixo = (
            "AnimalModuleReporter."
            "report_average_nutrient_requirements."
            f"avg_rqmts_for_{categoria}_PEN_{id_baia}."
        )

        padrao = re.escape(prefixo) + r"(\w+) \(([^)]+)\)"

        for coluna in resultados.columns:

            correspondencia = re.fullmatch(padrao, coluna)

            if correspondencia is None:
                continue

            nutriente = correspondencia.group(1)
            unidade = correspondencia.group(2)

            valores = resultados[coluna].dropna()

            # Ignora informações não numéricas, como
            # objetos contendo requisitos de aminoácidos.
            if not pd.api.types.is_numeric_dtype(valores):
                continue

            if len(valores) != len(dias):
                raise ValueError(
                    f"Registros incompatíveis na baia {id_baia}, "
                    f"variável {nutriente}."
                )

            for dia, valor in zip(dias, valores):

                registros.append({
                    "dia": dia,
                    "id_baia": id_baia,
                    "categoria": categoria,
                    "nutriente": nutriente,
                    "unidade": unidade,
                    "exigencia": float(valor),
                })

    if not registros:
        raise ValueError(
            "Nenhuma exigência nutricional encontrada."
        )

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia", "nutriente"])
        .reset_index(drop=True)
    )

def extrair_oferta_nutricional(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai a oferta nutricional diária por animal
    em cada baia.

    Mantém os nomes e unidades originais do RuFaS.
    """

    baias = identificar_baias(resultados)
    dias = extrair_producao_leite(resultados)["dia"].tolist()

    registros = []

    for id_baia, categoria in baias.items():

        prefixo = (
            "AnimalModuleReporter.report_nutrient_amounts."
            f"ration_nutrient_amount_for_{categoria}_PEN_{id_baia}."
        )

        padrao = re.escape(prefixo) + r"(\w+) \(([^)]+)\)"

        for coluna in resultados.columns:

            correspondencia = re.fullmatch(padrao, coluna)

            if correspondencia is None:
                continue

            nutriente = correspondencia.group(1)
            unidade = correspondencia.group(2)

            valores = resultados[coluna].dropna()

            # Considera somente informações numéricas.
            if not pd.api.types.is_numeric_dtype(valores):
                continue

            # Verifica a quantidade de registros diários.
            if len(valores) != len(dias):
                raise ValueError(
                    f"Registros incompatíveis na baia {id_baia}, "
                    f"variável {nutriente}."
                )

            for dia, valor in zip(dias, valores):

                registros.append({
                    "dia": dia,
                    "id_baia": id_baia,
                    "categoria": categoria,
                    "nutriente": nutriente,
                    "unidade": unidade,
                    "oferta": float(valor),
                })

    if not registros:
        raise ValueError(
            "Nenhuma oferta nutricional encontrada."
        )

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia", "nutriente"])
        .reset_index(drop=True)
    )

def converter_booleano(valor) -> bool:
    """
    Converte um indicador booleano do CSV
    sem interpretar incorretamente textos.
    """

    texto = str(valor).strip().lower()

    if texto == "true":
        return True

    if texto == "false":
        return False

    raise ValueError(
        f"Indicador booleano inválido: {valor}"
    )

def extrair_avaliacao_nutricional(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai as margens nutricionais e os indicadores
    de aprovação de cada restrição.

    Preserva os resultados originais do avaliador RuFaS.
    """

    baias = identificar_baias(resultados)
    dias = extrair_producao_leite(resultados)["dia"].tolist()

    registros = []

    for id_baia, categoria in baias.items():

        prefixo = (
            "AnimalModuleReporter."
            "report_average_nutrient_evaluation_results."
        )

        prefixo_margem = (
            prefixo
            + f"avg_eval_results_for_{categoria}_PEN_{id_baia}."
        )

        prefixo_validacao = (
            prefixo
            + f"avg_eval_report_for_{categoria}_PEN_{id_baia}."
        )

        padrao = (
            re.escape(prefixo_margem)
            + r"(\w+)_difference \(([^)]+)\)"
        )

        for coluna in resultados.columns:

            correspondencia = re.fullmatch(padrao, coluna)

            if correspondencia is None:
                continue

            restricao = correspondencia.group(1)
            unidade = correspondencia.group(2)

            coluna_validacao = (
                prefixo_validacao
                + f"{restricao}_acceptable (unitless)"
            )

            # Seleciona as duas colunas conjuntamente,
            # preservando o alinhamento dos registros.
            dados = resultados[
                [coluna, coluna_validacao]
            ].dropna(how="all")

            # Restrição não aplicável à categoria.
            if dados.empty:
                continue

            if (
                len(dados) != len(dias)
                or dados.isna().any().any()
            ):
                raise ValueError(
                    f"Avaliação incompleta na baia {id_baia}, "
                    f"restrição {restricao}."
                )

            for dia, (margem, aprovado) in zip(
                dias,
                dados.itertuples(index=False, name=None)
            ):

                registros.append({
                    "dia": dia,
                    "id_baia": id_baia,
                    "categoria": categoria,
                    "restricao": restricao,
                    "unidade": unidade,
                    "margem": float(margem),
                    "aprovado": converter_booleano(aprovado),
                })

    if not registros:
        raise ValueError(
            "Nenhuma avaliação nutricional encontrada."
        )

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia", "restricao"])
        .reset_index(drop=True)
    )

def extrair_validacao_dietas(
    resultados: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai a aprovação nutricional geral das dietas
    de acordo com a categoria animal.
    """

    baias = identificar_baias(resultados)
    dias = extrair_producao_leite(resultados)["dia"].tolist()

    registros = []

    for id_baia, categoria in baias.items():

        # Bezerros não utilizam o otimizador.
        if categoria == "CALF":
            continue

        if categoria == "LAC_COW":
            indicador = "is_valid_cow_ration"

        elif categoria in (
            "GROWING",
            "CLOSE_UP",
            "GROWING_AND_CLOSE_UP"
        ):
            indicador = "is_valid_heifer_ration"

        else:
            raise ValueError(
                f"Categoria não suportada: {categoria}"
            )

        coluna = (
            "AnimalModuleReporter."
            "report_average_nutrient_evaluation_results."
            f"avg_eval_report_for_{categoria}_PEN_{id_baia}."
            f"{indicador} (unitless)"
        )

        valores = resultados[coluna].dropna().tolist()

        if len(valores) != len(dias):
            raise ValueError(
                f"Validação incompleta na baia {id_baia}."
            )

        for dia, valor in zip(dias, valores):

            registros.append({
                "dia": dia,
                "id_baia": id_baia,
                "categoria": categoria,
                "dieta_aprovada": converter_booleano(valor),
            })

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia"])
        .reset_index(drop=True)
    )

def calcular_balanco_nutricional(
    exigencias: pd.DataFrame,
    oferta: pd.DataFrame
) -> pd.DataFrame:
    """
    Compara as exigências nutricionais com a oferta
    de nutrientes das dietas.

    Os valores são expressos por animal e por dia.
    Não determina a aprovação nutricional da dieta.
    """

    chaves = ["dia", "id_baia", "categoria"]

    # Transforma os nutrientes em colunas.
    requisitos = exigencias.pivot(
        index=chaves,
        columns="nutriente",
        values="exigencia"
    )

    fornecimento = oferta.pivot(
        index=chaves,
        columns="nutriente",
        values="oferta"
    )

    registros = []

    for indice, req in requisitos.iterrows():

        dia, id_baia, categoria = indice

        # Bezerros não fazem parte da otimização.
        if categoria == "CALF":
            continue

        sup = fornecimento.loc[indice]

        # Associa exigências e ofertas nas mesmas unidades.
        nutrientes = [
            (
                "materia_seca",
                "kg",
                req["DMIest_requirement"],
                sup["dm"]
            ),
            (
                "proteina_metabolizavel",
                "g",
                req["MP_requirement"],
                sup["metabolizable_protein"]
            ),
            (
                "calcio",
                "g",
                req["Ca_requirement"],
                sup["calcium"] * 1000
            ),
            (
                "fosforo",
                "g",
                max(req["P_req"], req["P_req_process"]),
                sup["phosphorus"] * 1000
            ),
            (
                "energia_manutencao_atividade",
                "Mcal",
                req["NEmaint_requirement"]
                + req["NEa_requirement"],
                sup["NE_maintenance_and_activity"]
            ),
            (
                "energia_crescimento",
                "Mcal",
                req["NEg_requirement"],
                sup["NE_growth"]
            ),
        ]

        # Restrição específica das vacas em lactação.
        if categoria == "LAC_COW":

            nutrientes.append((
                "energia_lactacao_gestacao",
                "Mcal",
                req["NEl_requirement"]
                + req["NEpreg_requirement"],
                sup["NE_lactation"]
            ))

        for nutriente, unidade, requerido, fornecido in nutrientes:

            diferenca = fornecido - requerido

            percentual = (
                diferenca / requerido * 100
                if requerido > 0
                else None
            )

            registros.append({
                "dia": dia,
                "id_baia": id_baia,
                "categoria": categoria,
                "nutriente": nutriente,
                "unidade": unidade,
                "exigencia": requerido,
                "oferta": fornecido,
                "diferenca": diferenca,
                "diferenca_percentual": percentual,
            })

    return (
        pd.DataFrame(registros)
        .sort_values(["dia", "id_baia", "nutriente"])
        .reset_index(drop=True)
    )

def extrair_metricas_otimizacao(
    dataframe: pd.DataFrame
) -> pd.DataFrame:
    """
    Extrai as métricas computacionais de todas as
    tentativas de otimização registradas pelo RuFaS.

    Cada linha representa uma tentativa de otimização
    de uma determinada baia.
    """

    prefixo = (
        "Pen._report_optimization_metrics."
        "optimization_metrics_for_pen_"
    )

    # Identifica as baias que possuem métricas.
    padrao = re.compile(
        re.escape(prefixo) + r"(\d+)\."
    )

    ids_baias = set()

    for coluna in dataframe.columns:

        correspondencia = padrao.match(coluna)

        if correspondencia:
            ids_baias.add(
                int(correspondencia.group(1))
            )

    if not ids_baias:
        raise ValueError(
            "Nenhuma métrica de otimização encontrada."
        )

    registros = []

    # Extrai os registros de cada baia.
    for id_baia in sorted(ids_baias):

        prefixo_baia = f"{prefixo}{id_baia}."

        colunas = {
            "simulation_day (simulation day)": "dia",
            "pen_id (unitless)": "id_baia",
            "animal_combination (unitless)": "categoria",
            "attempt_number (unitless)": "tentativa",
            "backend_used (unitless)": "backend",
            "preparation_time (s)": "tempo_preparacao",
            "solver_time (s)": "tempo_metodo",
            "optimization_time (s)": "tempo_otimizacao",
            "optimization_success (unitless)": "sucesso",
        }

        mapeamento = {
            f"{prefixo_baia}{original}": novo
            for original, novo in colunas.items()
        }

        # Verifica se todas as colunas necessárias existem.
        faltantes = [
            coluna
            for coluna in mapeamento
            if coluna not in dataframe.columns
        ]

        if faltantes:
            raise ValueError(
                f"Métricas incompletas na baia {id_baia}: "
                f"{faltantes}"
            )

        # Seleciona e renomeia as colunas.
        dados = dataframe[
            list(mapeamento)
        ].copy()

        dados = dados.rename(columns=mapeamento)

        # Remove somente linhas completamente vazias.
        dados = dados.dropna(how="all")

        # Não permite registros parcialmente preenchidos.
        if dados.isna().any().any():
            raise ValueError(
                f"Registros incompletos na baia {id_baia}."
            )

        registros.append(dados)

    # Reúne os registros de todas as baias.
    resultado = pd.concat(
        registros,
        ignore_index=True
    )

    # Converte identificadores para inteiros.
    for coluna in ["dia", "id_baia", "tentativa"]:
        resultado[coluna] = resultado[coluna].astype(int)

    # Converte os tempos para valores numéricos.
    for coluna in [
        "tempo_preparacao",
        "tempo_metodo",
        "tempo_otimizacao"
    ]:
        resultado[coluna] = pd.to_numeric(
            resultado[coluna],
            errors="raise"
        )

    # Reutiliza nossa função de conversão de booleanos.
    resultado["sucesso"] = resultado["sucesso"].map(
        converter_booleano
    )

    return (
        resultado
        .sort_values(["dia", "id_baia", "tentativa"])
        .reset_index(drop=True)
    )

def extrair_simulacao(
    caminho_csv: str | Path,
    caminho_json: str | Path
) -> dict[str, pd.DataFrame]:
    """
    Extrai e organiza todos os resultados de uma
    simulação do RuFaS.
    """

    # Carregamento dos arquivos.
    resultados = carregar_resultados(caminho_csv)
    precos = carregar_precos(caminho_json)

    # Produção e composição do rebanho.
    producao = extrair_producao_leite(resultados)
    animais = extrair_animais_por_baia(resultados)

    # Composição das dietas.
    dietas = extrair_dietas(resultados)

    # Análise econômica.
    custos = calcular_custos(dietas, precos)
    custos_baias = resumir_custos_por_baia(custos)
    custos_rebanho = resumir_custos_por_rebanho(
        custos_baias
    )

    # Análise nutricional.
    exigencias = extrair_exigencias_nutricionais(
        resultados
    )

    oferta = extrair_oferta_nutricional(resultados)

    avaliacao = extrair_avaliacao_nutricional(
        resultados
    )

    validacao = extrair_validacao_dietas(resultados)

    balanco = calcular_balanco_nutricional(
        exigencias, oferta
    )

    metricas_otimizacao = extrair_metricas_otimizacao(resultados)
    validar_metricas_otimizacao(metricas_otimizacao)

    # Reúne todos os DataFrames.
    return {
        "producao": producao,
        "animais": animais,
        "dietas": dietas,
        "custos": custos,
        "custos_baias": custos_baias,
        "custos_rebanho": custos_rebanho,
        "exigencias": exigencias,
        "oferta": oferta,
        "avaliacao": avaliacao,
        "validacao": validacao,
        "balanco": balanco,
        "metricas_otimizacao": metricas_otimizacao,
    }

def validar_metricas_otimizacao(
    metricas: pd.DataFrame,
    backend_esperado: str | None = None
) -> None:
    """
    Valida a integridade das métricas computacionais
    extraídas dos resultados do RuFaS.
    """

    if metricas.empty:
        raise ValueError(
            "Nenhuma métrica de otimização disponível."
        )

    colunas_tempos = [
        "tempo_preparacao",
        "tempo_metodo",
        "tempo_otimizacao",
    ]

    tempos = metricas[colunas_tempos].to_numpy(
        dtype=float
    )

    # Verifica valores infinitos ou inválidos.
    if not np.isfinite(tempos).all():
        raise ValueError(
            "Foram encontrados tempos não finitos."
        )

    # Verifica tempos negativos.
    if (tempos < 0).any():
        raise ValueError(
            "Foram encontrados tempos negativos."
        )

    # Verifica a consistência dos tempos registrados.
    soma_tempos = (
        metricas["tempo_preparacao"]
        + metricas["tempo_metodo"]
    )

    if not np.allclose(
        metricas["tempo_otimizacao"],
        soma_tempos,
        atol=1e-6,
        rtol=0
    ):
        raise ValueError(
            "Inconsistência nos tempos de otimização."
        )

    # Verifica identificadores das tentativas.
    if (
        (metricas["tentativa"] < 1).any()
        or (metricas["dia"] < 0).any()
        or (metricas["id_baia"] < 0).any()
    ):
        raise ValueError(
            "Identificadores de otimização inválidos."
        )

    # Verifica os backends registrados.
    if not metricas["backend"].isin(
        ["highs", "slsqp"]
    ).all():
        raise ValueError(
            "Backend de otimização desconhecido."
        )

    # Confirma o backend esperado, quando informado.
    if backend_esperado is not None:

        if not (
            metricas["backend"] == backend_esperado
        ).all():
            raise ValueError(
                f"Backend diferente do esperado: "
                f"{backend_esperado}."
            )

def resumir_otimizacao_por_baia(
    metricas: pd.DataFrame
) -> pd.DataFrame:
    """
    Agrupa as métricas computacionais por baia
    e categoria animal.
    """

    resumo = (
        metricas
        .groupby(
            ["id_baia", "categoria"],
            as_index=False
        )
        .agg(
            total_tentativas=("sucesso", "size"),

            tentativas_sucesso=("sucesso", "sum"),

            tempo_preparacao_s=(
                "tempo_preparacao", "sum"
            ),

            tempo_metodo_s=(
                "tempo_metodo", "sum"
            ),

            tempo_otimizacao_s=(
                "tempo_otimizacao", "sum"
            ),

            tempo_medio_tentativa_s=(
                "tempo_otimizacao", "mean"
            ),

            tempo_mediano_tentativa_s=(
                "tempo_otimizacao", "median"
            ),
        )
    )

    # Calcula o número de tentativas malsucedidas.
    resumo["tentativas_falha"] = (
        resumo["total_tentativas"]
        - resumo["tentativas_sucesso"]
    )

    # Calcula a taxa de sucesso.
    resumo["taxa_sucesso"] = (
        resumo["tentativas_sucesso"]
        / resumo["total_tentativas"] * 100
    )

    return resumo

def gerar_resumo_computacional(
    metricas: pd.DataFrame
) -> dict:
    """
    Calcula os indicadores de desempenho computacional
    das tentativas de otimização.
    """

    total_tentativas = len(metricas)

    if total_tentativas == 0:
        raise ValueError(
            "Nenhuma tentativa de otimização registrada."
        )

    # Contabiliza os resultados das tentativas.
    sucessos = int(metricas["sucesso"].sum())

    falhas = total_tentativas - sucessos

    # Calcula os tempos acumulados.
    tempo_preparacao = metricas["tempo_preparacao"].sum()

    tempo_metodo = metricas["tempo_metodo"].sum()

    tempo_otimizacao = metricas["tempo_otimizacao"].sum()

    return {
        "total_tentativas": total_tentativas,
        "tentativas_sucesso": sucessos,
        "tentativas_falha": falhas,

        "taxa_sucesso_tentativas": (
            sucessos / total_tentativas * 100
        ),

        "tempo_preparacao_s": tempo_preparacao,

        "tempo_metodo_s": tempo_metodo,

        "tempo_otimizacao_s": tempo_otimizacao,

        "tempo_medio_tentativa_ms": (
            tempo_otimizacao / total_tentativas * 1000
        ),

        "tempo_minimo_tentativa_ms": (
            metricas["tempo_otimizacao"].min() * 1000
        ),

        "tempo_maximo_tentativa_ms": (
            metricas["tempo_otimizacao"].max() * 1000
        ),

        "tempo_mediano_tentativa_ms": (
            metricas["tempo_otimizacao"].median() * 1000
        ),
    }

def gerar_resumo_simulacao(
    simulacao: dict[str, pd.DataFrame]
) -> dict[str, int | float | None]:
    """
    Calcula os principais indicadores econômicos,
    produtivos e nutricionais da simulação.
    """

    producao = simulacao["producao"]
    animais = simulacao["animais"]
    custos = simulacao["custos_rebanho"]
    validacao = simulacao["validacao"]

    dias = len(producao)

    leite_total = float(
        producao["leite_kg"].sum()
    )

    custo_total = float(
        custos["custo_rebanho"].sum()
    )

    materia_seca_total = float(
        custos["materia_seca_rebanho"].sum()
    )

    # Soma dos animais presentes em cada dia.
    animais_dia = int(
        animais["numero_animais"].sum()
    )

    dietas_avaliadas = len(validacao)

    dietas_aprovadas = int(
        validacao["dieta_aprovada"].sum()
    )

    resumo_computacional = gerar_resumo_computacional(
    simulacao["metricas_otimizacao"]
    )

    return {
        "dias_simulados": dias,

        "media_animais": (
            animais_dia / dias if dias > 0 else None
        ),

        "leite_total_kg": leite_total,

        "leite_medio_diario_kg": (
            leite_total / dias if dias > 0 else None
        ),

        "materia_seca_total_kg": materia_seca_total,

        "custo_total": custo_total,

        "custo_medio_diario": (
            custo_total / dias if dias > 0 else None
        ),

        "custo_medio_animal_dia": (
            custo_total / animais_dia
            if animais_dia > 0 else None
        ),

        "custo_por_kg_leite": (
            custo_total / leite_total
            if leite_total > 0 else None
        ),

        "dietas_avaliadas": dietas_avaliadas,

        "dietas_aprovadas": dietas_aprovadas,

        "dietas_reprovadas": (
            dietas_avaliadas - dietas_aprovadas
        ),

        "taxa_aprovacao": (
            dietas_aprovadas / dietas_avaliadas * 100
            if dietas_avaliadas > 0 else None
        ),

        **resumo_computacional,
    }

def obter_dias_simulados(
    simulacao: dict[str, pd.DataFrame],
) -> list[int]:
    """
    Identifica os dias disponíveis nos
    resultados de produção da simulação.

    Retorna os dias em ordem crescente.
    """

    producao = simulacao["producao"]

    if producao["dia"].duplicated().any():

        raise ValueError(
            "Foram encontrados dias duplicados "
            "nos resultados de produção."
        )

    return sorted(
        int(dia)
        for dia in producao["dia"].unique()
    )

def filtrar_simulacao_por_dias(
    simulacao: dict[str, pd.DataFrame],
    dias: list[int],
) -> dict[str, pd.DataFrame]:
    """
    Cria uma cópia dos resultados da simulação,
    considerando somente os dias selecionados.

    Preserva os resultados originais.
    """

    dias_selecionados = set(dias)

    if not dias_selecionados:

        raise ValueError(
            "Nenhum dia selecionado para análise."
        )

    # Identifica os dias disponíveis.
    dias_disponiveis = set(
        obter_dias_simulados(simulacao)
    )

    # Verifica se todos os dias solicitados existem.
    if not dias_selecionados.issubset(
        dias_disponiveis
    ):

        raise ValueError(
            "Existem dias selecionados que não "
            "estão disponíveis na simulação."
        )

    simulacao_filtrada = {}

    # Filtra todos os DataFrames diários.
    for nome, dataframe in simulacao.items():

        if "dia" in dataframe.columns:

            simulacao_filtrada[nome] = (
                dataframe[
                    dataframe["dia"].isin(
                        dias_selecionados
                    )
                ]
                .copy()
                .reset_index(drop=True)
            )

        else:

            # Preserva informações sem dimensão diária.
            simulacao_filtrada[nome] = (
                dataframe.copy()
            )

    return simulacao_filtrada

if __name__ == "__main__":

    pasta_resultados = Path("output/CSVs")

    caminho_csv = max(
        pasta_resultados.glob("experiment_nrc_highs*.csv"),
        key=lambda arquivo: arquivo.stat().st_mtime
    )

    caminho_json = Path(
        "input/data/feed/experiment_nrc_feed.json"
    )

    simulacao = extrair_simulacao(
        caminho_csv,
        caminho_json
    )

    resumo = gerar_resumo_simulacao(simulacao)

    print("\n--- ARQUIVO ANALISADO ---")
    print(caminho_csv.name)

    print("\n--- DATAFRAMES EXTRAÍDOS ---")

    for nome, dataframe in simulacao.items():
        print(f"{nome}: {dataframe.shape}")

    print("\n--- RESUMO DA SIMULAÇÃO ---")

    for nome, valor in resumo.items():

        if isinstance(valor, float):
            print(f"{nome}: {valor:.4f}")
        else:
            print(f"{nome}: {valor}")