"""Validação nutricional das soluções do otimizador linear."""

import numpy as np

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
    RationOptimizer,
)

from RUFAS.biophysical.animal.ration.linear.nrc.energy import (
    validate_energy_constraints,
)

from RUFAS.biophysical.animal.ration.linear.nrc.protein import (
    validate_protein_constraints,
)


def validate_tolerance(tolerance: float) -> None:
    """Verifica se a tolerância numérica é válida."""

    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError(
            "A tolerância deve ser finita e não negativa."
        )


def validate_margins(
    margins: dict[str, float],
    tolerance: float,
) -> bool:
    """Verifica se todas as folgas atendem à tolerância."""

    return all(
        np.isfinite(margin) and margin >= -tolerance
        for margin in margins.values()
    )


def validate_feed_bounds(
    ration_config: RationConfig,
    quantities: dict[int, float],
    tolerance: float = 1e-6,
) -> tuple[bool, dict[str, float]]:
    """Valida os limites de inclusão dos ingredientes."""

    validate_tolerance(tolerance)

    expected_ids = {
        feed.rufas_id
        for feed in ration_config.feeds_used
    }

    # A dieta deve conter exatamente os ingredientes esperados.
    if set(quantities) != expected_ids:
        return False, {}

    margins = {}

    for i, feed in enumerate(ration_config.feeds_used):

        feed_id = feed.rufas_id
        quantity = float(quantities[feed_id])

        minimum = ration_config.feed_minimum_list[i]
        maximum = ration_config.feed_maximum_list[i]

        margins[f"feed_{feed_id}_lower"] = quantity - minimum
        margins[f"feed_{feed_id}_upper"] = maximum - quantity

    return validate_margins(margins, tolerance), margins


def validate_basic_constraints(
    ration_config: RationConfig,
    quantities: dict[int, float],
    tolerance: float = 1e-6,
) -> tuple[bool, dict[str, float]]:
    """Valida as oito restrições nutricionais básicas."""

    validate_tolerance(tolerance)

    decision_vector = np.array([
        quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    # Reutiliza diretamente as restrições originais do RuFaS.
    constraints = {
        "dmi_lower": RationOptimizer.DMI_constraint_lower,
        "dmi_upper": RationOptimizer.DMI_constraint_upper,
        "ndf_lower": RationOptimizer.NDF_constraint_lower,
        "ndf_upper": RationOptimizer.NDF_constraint_upper,
        "forage_ndf": RationOptimizer.forage_NDF_constraint,
        "fat_upper": RationOptimizer.fat_constraint,
        "calcium_lower": RationOptimizer.calcium_constraint,
        "phosphorus_lower": RationOptimizer.phosphorus_constraint,
    }

    margins = {
        name: constraint(decision_vector, ration_config)
        for name, constraint in constraints.items()
    }

    return validate_margins(margins, tolerance), margins


def validate_nonlinear_constraints(
    ration_config: RationConfig,
    quantities: dict[int, float],
    energy_tolerance: float = 1e-6,
    protein_tolerance: float = 1e-6,
) -> tuple[bool, dict[str, float]]:
    """Valida conjuntamente a energia e a proteína NRC."""

    energy_feasible, energy_margins = validate_energy_constraints(
        ration_config,
        quantities,
        energy_tolerance,
    )

    protein_feasible, protein_margins = validate_protein_constraints(
        ration_config,
        quantities,
        protein_tolerance,
    )

    margins = {
        **energy_margins,
        **protein_margins,
    }

    return energy_feasible and protein_feasible, margins


def validate_solution(
    ration_config: RationConfig,
    quantities: dict[int, float],
    basic_tolerance: float = 1e-6,
    energy_tolerance: float = 1e-6,
    protein_tolerance: float = 1e-6,
    bounds_tolerance: float = 1e-6,
) -> tuple[bool, dict[str, float]]:
    """Realiza a validação completa de uma dieta NRC."""

    for tolerance in (
        basic_tolerance,
        energy_tolerance,
        protein_tolerance,
        bounds_tolerance,
    ):
        validate_tolerance(tolerance)

    # 1. Limites individuais dos ingredientes.
    bounds_feasible, bounds_margins = validate_feed_bounds(
        ration_config,
        quantities,
        bounds_tolerance,
    )

    if not bounds_feasible:
        return False, bounds_margins

    # Evita cálculos nutricionais com consumo inválido.
    total_dmi = sum(quantities.values())

    if not np.isfinite(total_dmi) or total_dmi <= 0:
        return False, bounds_margins

    # 2. Restrições nutricionais básicas.
    basic_feasible, basic_margins = validate_basic_constraints(
        ration_config,
        quantities,
        basic_tolerance,
    )

    # 3. Restrições não lineares de energia e proteína.
    nonlinear_feasible, nonlinear_margins = (
        validate_nonlinear_constraints(
            ration_config,
            quantities,
            energy_tolerance,
            protein_tolerance,
        )
    )

    # 4. Consolida todas as folgas.
    margins = {
        **bounds_margins,
        **basic_margins,
        **nonlinear_margins,
    }

    feasible = (
        bounds_feasible
        and basic_feasible
        and nonlinear_feasible
    )

    return feasible, margins
