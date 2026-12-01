"""Restrição de gordura máxima da dieta."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)

from RUFAS.biophysical.animal.animal_module_constants import (
    AnimalModuleConstants,
)


def add_fat_constraint(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
) -> None:
    """
    Adiciona o limite máximo de gordura da dieta.

    Referência:
    RationOptimizer.fat_constraint()
    """

    # Matéria seca total.
    total_dmi = pulp.lpSum(variables)

    # Soma ponderada dos percentuais de extrato etéreo.
    weighted_fat = pulp.lpSum(
        ration_config.EE_list[i] * variables[i]
        for i in range(len(variables))
    )

    maximum_fat = AnimalModuleConstants.MAXIMUM_RATION_FAT

    model += (
        weighted_fat <= maximum_fat * total_dmi,
        "Fat_Maximum",
    )