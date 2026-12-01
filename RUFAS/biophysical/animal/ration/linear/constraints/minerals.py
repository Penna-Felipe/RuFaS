"""Restrições de cálcio e fósforo da dieta."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    FeedInRation,
    NutritionSupplyCalculator,
)


def add_mineral_constraints(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
) -> None:
    """
    Adiciona as restrições de cálcio e fósforo.

    Utiliza os coeficientes calculados pelas funções
    nutricionais originais do RuFaS.

    Referências:
    - RationOptimizer.calcium_constraint()
    - RationOptimizer.phosphorus_constraint()
    """

    # Coeficientes em gramas de mineral digestível
    # por kg de matéria seca.
    calcium_coefficients = []
    phosphorus_coefficients = []

    for feed in ration_config.feeds_used:

        # Representa 1 kg de matéria seca do ingrediente.
        unit_feed = FeedInRation(
            amount=1.0,
            info=feed,
        )

        calcium_supply = (
            NutritionSupplyCalculator.calculate_calcium_supply(
                [unit_feed]
            )
        )

        phosphorus_supply = (
            NutritionSupplyCalculator.calculate_phosphorus_supply(
                [unit_feed]
            )
        )

        calcium_coefficients.append(calcium_supply)
        phosphorus_coefficients.append(phosphorus_supply)

    # Oferta total de cálcio.
    total_calcium = pulp.lpSum(
        calcium_coefficients[i] * variables[i]
        for i in range(len(variables))
    )

    # Oferta total de fósforo.
    total_phosphorus = pulp.lpSum(
        phosphorus_coefficients[i] * variables[i]
        for i in range(len(variables))
    )

    # Exigência de cálcio.
    calcium_requirement = (
        ration_config.animal_requirements.calcium
    )

    # Preserva a regra original do RuFaS para o fósforo.
    phosphorus_requirement = max(
        ration_config.animal_requirements.phosphorus,
        ration_config.animal_requirements.process_based_phosphorus,
    )

    # Restrição de cálcio.
    model += (
        total_calcium >= calcium_requirement,
        "Calcium_Minimum",
    )

    # Restrição de fósforo.
    model += (
        total_phosphorus >= phosphorus_requirement,
        "Phosphorus_Minimum",
    )