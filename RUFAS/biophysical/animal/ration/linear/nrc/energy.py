"""Modelagem e validação das restrições energéticas NRC."""

import numpy as np
import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
    RationOptimizer,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    FeedInRation,
    NutritionSupplyCalculator,
)

from RUFAS.biophysical.animal.ration.linear.nrc.categories import (
    requires_lactation_constraints,
)


def calculate_energy_coefficients(
    ration_config: RationConfig,
    reference_quantities: dict[int, float],
) -> tuple[list[float], list[float], list[float]]:
    """
    Calcula os coeficientes de energia líquida de manutenção,
    lactação e crescimento (Mcal/kg de MS).

    Os coeficientes são fixados a partir da dieta de referência.
    """

    reference_vector = np.array([
        reference_quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    # Reutiliza os parâmetros energéticos originais do RuFaS.
    _, _, actual_de, actual_me = (
        RationOptimizer._calculate_NE_parameters(
            reference_vector,
            ration_config,
        )
    )

    maintenance = []
    lactation = []
    growth = []

    for feed in ration_config.feeds_used:

        # Contribuição energética de 1 kg de matéria seca.
        unit_feed = FeedInRation(amount=1.0, info=feed)

        maintenance.append(
            NutritionSupplyCalculator.calculate_actual_maintenance_net_energy(
                feeds=[unit_feed],
                actual_metabolizable_energy=actual_me,
            )
        )

        lactation.append(
            NutritionSupplyCalculator.calculate_actual_lactation_net_energy(
                feeds=[unit_feed],
                actual_metabolizable_energy=actual_me,
                actual_digestible_energy=actual_de,
            )
        )

        growth.append(
            NutritionSupplyCalculator.calculate_actual_growth_net_energy(
                feeds=[unit_feed],
                actual_metabolizable_energy=actual_me,
            )
        )

    return maintenance, lactation, growth


def add_energy_constraints(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
    energy_coefficients: tuple[list[float], list[float], list[float]],
) -> None:
    """Adiciona as restrições energéticas conforme a categoria animal."""

    maintenance, lactation, growth = energy_coefficients

    requirements = ration_config.animal_requirements

    is_lactating_category = requires_lactation_constraints(
        ration_config.animal_combination
    )

    # Manutenção e atividade: todas as categorias suportadas.
    model += (
        pulp.lpDot(maintenance, variables)
        >= requirements.maintenance_energy + requirements.activity_energy,
        "Maintenance_Activity_Energy_Minimum",
    )

    # Lactação e gestação: somente para LAC_COW,
    # conforme a seleção de restrições original do RuFaS.
    if is_lactating_category:
        model += (
            pulp.lpDot(lactation, variables)
            >= requirements.lactation_energy + requirements.pregnancy_energy,
            "Lactation_Pregnancy_Energy_Minimum",
        )

    # Crescimento: todas as categorias suportadas.
    model += (
        pulp.lpDot(growth, variables)
        >= requirements.growth_energy,
        "Growth_Energy_Minimum",
    )

def add_total_energy_constraint(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
    energy_coefficients: tuple[list[float], list[float], list[float]],
    energy_case: str,
) -> None:
    """Adiciona a restrição de energia total quando aplicável."""

    requires_total_energy = requires_lactation_constraints(
        ration_config.animal_combination
    )

    # As demais categorias não utilizam energia total.
    if not requires_total_energy:

        if energy_case != "not_applicable":
            raise ValueError(
                f"Caso energético incompatível: {energy_case}"
            )

        return

    maintenance, lactation, growth = energy_coefficients

    coefficients_by_case = {
        "maintenance": maintenance,
        "lactation": lactation,
        "growth": growth,
    }

    if energy_case not in coefficients_by_case:
        raise ValueError(
            f"Caso energético inválido: {energy_case}"
        )

    model += (
        pulp.lpDot(coefficients_by_case[energy_case], variables)
        >= ration_config.animal_requirements.total_energy_requirement,
        f"Total_Energy_{energy_case}",
    )

def validate_energy_constraints(
    ration_config: RationConfig,
    quantities: dict[int, float],
    tolerance: float = 1e-6,
) -> tuple[bool, dict[str, float]]:
    """Valida as restrições energéticas aplicáveis à categoria."""

    decision_vector = np.array([
        quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    is_lactating_category = requires_lactation_constraints(
        ration_config.animal_combination
    )

    # Restrições comuns a todas as categorias suportadas.
    constraints = {
        "maintenance": RationOptimizer.NE_maintenance_and_activity_constraint,
        "growth": RationOptimizer.NE_growth_constraint,
    }

    # Restrições adicionais para LAC_COW.
    if is_lactating_category:
        constraints.update({
            "lactation": RationOptimizer.NE_lactation_constraint,
            "total": RationOptimizer.NE_total_constraint,
        })

    margins = {
        name: constraint(decision_vector, ration_config)
        for name, constraint in constraints.items()
    }

    feasible = all(
        np.isfinite(margin) and margin >= -tolerance
        for margin in margins.values()
    )

    return feasible, margins