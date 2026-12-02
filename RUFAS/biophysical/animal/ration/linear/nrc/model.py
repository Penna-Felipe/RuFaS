"""Construção do modelo linear de formulação de dietas NRC."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)

from RUFAS.biophysical.animal.ration.linear.model import (
    build_base_model,
)

from RUFAS.biophysical.animal.ration.linear.nrc.energy import (
    calculate_energy_coefficients,
    add_energy_constraints,
    add_total_energy_constraint,
)

from RUFAS.biophysical.animal.ration.linear.nrc.protein import (
    calculate_protein_coefficients,
    add_protein_constraints,
)


def build_nrc_model(
    ration_config: RationConfig,
    reference_quantities: dict[int, float],
    energy_case: str,
    protein_case: str,
    protein_coefficients: tuple[
        list[float],
        list[float],
        list[float],
        list[float],
    ] | None = None,
) -> tuple[pulp.LpProblem, list[pulp.LpVariable]]:
    """
    Constrói o modelo linear NRC utilizando coeficientes
    nutricionais fixados a partir de uma dieta de referência.

    Não executa o solver.
    """

    # Calcula os coeficientes nutricionais.
    energy_coefficients = calculate_energy_coefficients(
        ration_config,
        reference_quantities,
    )

    # Calcula os coeficientes proteicos caso não tenham
    # sido fornecidos pelo algoritmo de otimização.
    if protein_coefficients is None:

        protein_coefficients = calculate_protein_coefficients(
            ration_config,
            reference_quantities,
        )

    # Constrói o modelo básico.
    model, variables = build_base_model(ration_config)

    # Restrições energéticas individuais.
    add_energy_constraints(
        model,
        variables,
        ration_config,
        energy_coefficients,
    )

    # Restrição de energia total.
    add_total_energy_constraint(
        model,
        variables,
        ration_config,
        energy_coefficients,
        energy_case,
    )

    # Restrições de proteína metabolizável.
    add_protein_constraints(
        model,
        variables,
        ration_config,
        protein_coefficients,
        protein_case,
    )

    return model, variables