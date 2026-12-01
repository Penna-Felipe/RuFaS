"""Restrições de consumo de matéria seca."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)


def add_dmi_constraints(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
) -> None:
    """
    Adiciona os limites de consumo de matéria seca.

    Preserva as restrições utilizadas pelo
    RationOptimizer original do RuFaS.
    """

    # Quantidade total de matéria seca (kg/animal/dia).
    total_dmi = pulp.lpSum(variables)

    # Exigências atual e inicial.
    current_dmi = ration_config.animal_requirements.dry_matter

    initial_dmi = ration_config.initial_dry_matter_requirement

    # Fração de tolerância do consumo.
    tolerance = ration_config.dmi_constraint_fraction

    # Limites de consumo.
    minimum_dmi = current_dmi * (1 - tolerance)

    maximum_dmi = initial_dmi * (1 + tolerance)

    # Restrição inferior.
    model += (
        total_dmi >= minimum_dmi,
        "DMI_Minimum",
    )

    # Restrição superior.
    model += (
        total_dmi <= maximum_dmi,
        "DMI_Maximum",
    )