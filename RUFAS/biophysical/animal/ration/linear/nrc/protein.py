"""Modelagem e validação das restrições proteicas NRC."""

import numpy as np
import pulp

from RUFAS.biophysical.animal.animal_module_constants import (
    AnimalModuleConstants,
)

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
    RationOptimizer,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    NutritionSupplyCalculator,
)


def calculate_protein_coefficients(
    ration_config: RationConfig,
    reference_quantities: dict[int, float],
) -> tuple[list[float], list[float], list[float], list[float]]:
    """
    Calcula os coeficientes proteicos NRC em g/kg de MS.

    Os coeficientes são fixados a partir da dieta de referência.
    """

    reference_vector = np.array([
        reference_quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    reference_feeds = RationOptimizer.convert_decision_vec_to_feeds(
        ration_config,
        reference_vector,
    )

    dmi = float(np.sum(reference_vector))
    body_weight = ration_config.pen_average_body_weight

    # Validação dos parâmetros da referência.
    if not np.isfinite(dmi) or dmi <= 0:
        raise ValueError("A matéria seca deve ser finita e positiva.")

    if not np.isfinite(body_weight) or body_weight <= 0:
        raise ValueError("O peso corporal deve ser finito e positivo.")

    # Reutiliza os cálculos nutricionais originais do RuFaS.
    calculator = NutritionSupplyCalculator

    nutrient_discount = calculator.calculate_nutrient_intake_discount(
        feeds=reference_feeds,
        body_weight=body_weight,
    )

    concentrate_percentage = calculator._calculate_percentage_of_concentrates(
        reference_feeds,
        dmi,
    )

    passage_rates = calculator._calculate_protein_passage_rates(
        reference_feeds,
        dmi,
        body_weight,
        concentrate_percentage,
    )

    rdp_percentages = calculator._calculate_rumen_degradable_protein_percentages(
        reference_feeds,
        passage_rates,
    )

    rup_percentages = calculator._calculate_rumen_undegradable_protein_percentages(
        reference_feeds,
        rdp_percentages,
    )

    microbial_tdn = []
    microbial_rdp = []
    digestible_rup = []
    endogenous = []

    # Coeficientes unitários de cada ingrediente.
    for feed in ration_config.feeds_used:

        feed_id = feed.rufas_id
        actual_tdn = feed.TDN * nutrient_discount

        microbial_tdn.append(
            actual_tdn * 0.01 * 0.13 * 1000
        )

        microbial_rdp.append(
            rdp_percentages[feed_id] * 0.01 * 0.85 * 1000
        )

        digestible_rup.append(
            rup_percentages[feed_id] * 0.01
            * feed.dRUP * 0.01 * 1000
        )

        endogenous.append(0.4 * 11.8)

    return microbial_tdn, microbial_rdp, digestible_rup, endogenous


def add_protein_constraints(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
    protein_coefficients: tuple[
        list[float], list[float], list[float], list[float]
    ],
    protein_case: str,
) -> None:
    """
    Adiciona as restrições de proteína metabolizável.

    A produção microbiana pode ser limitada pelo TDN ou pela RDP.
    Ofertas e exigências expressas em g/dia.
    """

    if protein_case not in ("tdn", "rdp"):
        raise ValueError(f"Regime proteico inválido: {protein_case}")

    tdn, rdp, rup, endogenous = protein_coefficients

    # Ofertas proteicas da dieta.
    microbial_tdn = pulp.lpDot(tdn, variables)
    microbial_rdp = pulp.lpDot(rdp, variables)

    digestible_rup = pulp.lpDot(rup, variables)
    endogenous_protein = pulp.lpDot(endogenous, variables)

    # Identifica o fator limitante da produção microbiana.
    if protein_case == "tdn":

        model += (
            microbial_tdn <= microbial_rdp,
            "Microbial_TDN_Limiting",
        )

        microbial_protein = 0.64 * microbial_tdn

    else:

        model += (
            microbial_rdp <= microbial_tdn,
            "Microbial_RDP_Limiting",
        )

        microbial_protein = 0.64 * microbial_rdp

    # Oferta total de proteína metabolizável.
    protein_supply = (
        microbial_protein
        + digestible_rup
        + endogenous_protein
    )

    minimum_protein = (
        ration_config.animal_requirements.metabolizable_protein
    )

    maximum_protein = (
        ration_config.initial_protein_requirement
        * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR
    )

    model += (
        protein_supply >= minimum_protein,
        "Metabolizable_Protein_Minimum",
    )

    model += (
        protein_supply <= maximum_protein,
        "Metabolizable_Protein_Maximum",
    )


def validate_protein_constraints(
    ration_config: RationConfig,
    quantities: dict[int, float],
    tolerance: float = 1e-6,
) -> tuple[bool, dict[str, float]]:
    """Valida a proteína pelas equações originais do RuFaS."""

    decision_vector = np.array([
        quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    constraints = {
        "protein_lower": RationOptimizer.protein_constraint_lower,
        "protein_upper": RationOptimizer.protein_constraint_upper,
    }

    margins = {
        name: constraint(decision_vector, ration_config)
        for name, constraint in constraints.items()
    }

    feasible = all(
        np.isfinite(margin) and margin >= -tolerance
        for margin in margins.values()
    )

    return feasible, margins

def evaluate_protein_approximation(
    ration_config: RationConfig,
    quantities: dict[int, float],
    protein_coefficients: tuple[
        list[float],
        list[float],
        list[float],
        list[float],
    ],
) -> dict[str, float | str]:
    """
    Compara a oferta proteica calculada pela aproximação
    linear com a oferta das equações originais do NRC.

    Todos os valores proteicos são expressos em g/dia.
    """

    # Constrói o vetor da dieta encontrada.
    decision_vector = np.array([
        quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    tdn, rdp, rup, endogenous = protein_coefficients

    # Calcula as ofertas utilizando os coeficientes fixos.
    microbial_tdn = float(
        np.dot(tdn, decision_vector)
    )

    microbial_rdp = float(
        np.dot(rdp, decision_vector)
    )

    digestible_rup = float(
        np.dot(rup, decision_vector)
    )

    endogenous_protein = float(
        np.dot(endogenous, decision_vector)
    )

    # Identifica o regime proteico limitante.
    protein_case = (
        "tdn"
        if microbial_tdn <= microbial_rdp
        else "rdp"
    )

    # Calcula a oferta proteica linear.
    linear_supply = (
        0.64 * min(microbial_tdn, microbial_rdp)
        + digestible_rup
        + endogenous_protein
    )

    # Recupera os limites nutricionais.
    minimum_protein = (
        ration_config.animal_requirements.metabolizable_protein
    )

    maximum_protein = (
        ration_config.initial_protein_requirement
        * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR
    )

    # Recupera a margem original da restrição inferior.
    original_lower_margin = (
        RationOptimizer.protein_constraint_lower(
            decision_vector,
            ration_config,
        )
    )

    # Reconstrói a oferta original a partir da margem.
    original_supply = (
        minimum_protein + original_lower_margin
    )

    # Calcula o erro da aproximação.
    approximation_error = (
        original_supply - linear_supply
    )

    return {
        "protein_case": protein_case,

        "minimum_protein": float(minimum_protein),
        "maximum_protein": float(maximum_protein),

        "linear_supply": float(linear_supply),
        "original_supply": float(original_supply),

        "approximation_error": float(
            approximation_error
        ),

        "linear_lower_margin": float(
            linear_supply - minimum_protein
        ),

        "original_lower_margin": float(
            original_supply - minimum_protein
        ),

        "linear_upper_margin": float(
            maximum_protein - linear_supply
        ),

        "original_upper_margin": float(
            maximum_protein - original_supply
        ),
    }