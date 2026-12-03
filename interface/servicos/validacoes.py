import math

import pandas as pd


CATEGORIAS = {
    "calf": "Bezerros",
    "growing": "Crescimento",
    "close_up": "Pré-parto",
    "lac_cow": "Vacas em lactação",
}

def valor_numerico_valido(valor) -> bool:
    """
    Verifica se um valor é numérico,
    finito e não negativo.
    """

    if isinstance(valor, bool):
        return False

    try:

        numero = float(valor)

        return (
            math.isfinite(numero)
            and numero >= 0
        )

    except (TypeError, ValueError, OverflowError):

        return False

def verificar_fontes_nutricionais(
    alimentos: pd.DataFrame,
    categoria: str,
) -> list[str]:
    """
    Identifica possíveis problemas nutricionais
    na seleção de ingredientes.

    Não determina a viabilidade da dieta.
    """

    avisos = []

    nome_categoria = CATEGORIAS.get(
        categoria,
        categoria,
    )

    # Verifica a presença de alimentos volumosos.
    possui_volumoso = (
        alimentos["feed_type"]
        .astype(str)
        .str.lower()
        .eq("forage")
        .any()
    )

    if not possui_volumoso:

        avisos.append(
            f"{nome_categoria}: nenhum alimento "
            "classificado como volumoso foi selecionado."
        )

    # Verifica a presença de alimentos com proteína.
    if not (alimentos["CP"] > 0).any():

        avisos.append(
            f"{nome_categoria}: nenhuma fonte "
            "de proteína bruta identificada."
        )

    # Verifica fontes de energia digestível.
    if not (alimentos["DE"] > 0).any():

        avisos.append(
            f"{nome_categoria}: nenhuma fonte "
            "de energia digestível identificada."
        )

    # Verifica fontes de cálcio.
    if not (alimentos["calcium"] > 0).any():

        avisos.append(
            f"{nome_categoria}: nenhuma fonte "
            "de cálcio identificada."
        )

    # Verifica fontes de fósforo.
    if not (alimentos["phosphorus"] > 0).any():

        avisos.append(
            f"{nome_categoria}: nenhuma fonte "
            "de fósforo identificada."
        )

    return avisos

def validar_configuracao_alimentar(
    configuracao: dict,
    biblioteca: pd.DataFrame,
    estoque: dict,
) -> dict:
    """
    Valida a configuração alimentar da propriedade.

    Retorna:
        erros: problemas que impedem a simulação.
        avisos: possíveis problemas na configuração.
        valida: indica ausência de erros estruturais.
    """

    erros = []
    avisos = []

    # Recupera os alimentos cadastrados na biblioteca.
    ids_biblioteca = set(
        biblioteca["rufas_id"]
    )

    nomes = (
        biblioteca
        .set_index("rufas_id")["nome_completo"]
        .to_dict()
    )

    # Recupera os alimentos configurados.
    alimentos = configuracao["feeds"]

    ids_configurados = [
        alimento["feed_type"]
        for alimento in alimentos
    ]

    conjunto_configurados = set(ids_configurados)

    # Verifica alimentos duplicados.
    if len(ids_configurados) != len(conjunto_configurados):

        erros.append(
            "Existem alimentos duplicados na configuração."
        )

    # Valida os alimentos cadastrados.
    for alimento in alimentos:

        id_alimento = alimento["feed_type"]

        nome = nomes.get(
            id_alimento,
            f"Alimento {id_alimento}",
        )

        # Verifica existência na biblioteca NRC.
        if id_alimento not in ids_biblioteca:

            erros.append(
                f"{nome}: não encontrado na biblioteca NRC."
            )

        # Valida o preço de compra.
        preco = alimento.get("purchased_feed_cost")

        if not valor_numerico_valido(preco):

            erros.append(
                f"{nome}: preço de compra inválido."
            )

        elif float(preco) == 0:

            avisos.append(
                f"{nome}: preço de compra igual a zero."
            )

        # Valida a quantidade em estoque.
        quantidade = estoque.get(id_alimento, 0.0)

        if not valor_numerico_valido(quantidade):

            erros.append(
                f"{nome}: quantidade em estoque inválida."
            )

    # Organiza as dietas por categoria.
    dietas = {
        dieta["animal_combination"]: dieta
        for dieta in configuracao["rations"]
    }

    # Verifica categorias duplicadas.
    if len(dietas) != len(configuracao["rations"]):

        erros.append(
            "Existem categorias animais duplicadas."
        )

    # Valida as categorias animais.
    for categoria, nome_categoria in CATEGORIAS.items():

        if categoria not in dietas:

            erros.append(
                f"{nome_categoria}: configuração ausente."
            )

            continue

        dieta = dietas[categoria]

        ids_dieta = [
            alimento["feed_type"]
            for alimento in dieta["feeds"]
        ]

        # Verifica se existem ingredientes.
        if not ids_dieta:

            erros.append(
                f"{nome_categoria}: nenhum alimento selecionado."
            )

            continue

        # Verifica ingredientes duplicados.
        if len(ids_dieta) != len(set(ids_dieta)):

            erros.append(
                f"{nome_categoria}: alimentos duplicados."
            )

        # Verifica alimentos removidos da lista geral.
        ids_ausentes = (
            set(ids_dieta) - conjunto_configurados
        )

        if ids_ausentes:

            nomes_ausentes = [
                nomes.get(id_alimento, str(id_alimento))
                for id_alimento in sorted(ids_ausentes)
            ]

            erros.append(
                f"{nome_categoria}: alimentos não cadastrados "
                "na propriedade: "
                + "; ".join(nomes_ausentes)
            )

        # Protege a dieta experimental dos bezerros.
        if categoria == "calf":

            if set(ids_dieta) != {202, 216}:

                erros.append(
                    "Bezerros: a dieta padrão deve conter "
                    "leite integral e concentrado inicial."
                )

            continue

        # Seleciona os dados nutricionais da categoria.
        alimentos_categoria = biblioteca[
            biblioteca["rufas_id"].isin(ids_dieta)
        ]

        # Executa as verificações preliminares.
        if not alimentos_categoria.empty:

            avisos.extend(
                verificar_fontes_nutricionais(
                    alimentos_categoria,
                    categoria,
                )
            )

    return {
        "erros": erros,
        "avisos": avisos,
        "valida": len(erros) == 0,
    }