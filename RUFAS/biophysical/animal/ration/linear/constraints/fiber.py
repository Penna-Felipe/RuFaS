"""Restrições de fibra em detergente neutro (FDN)."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)

from RUFAS.biophysical.animal.animal_module_constants import (
    AnimalModuleConstants,
)

from RUFAS.data_structures.feed_storage_to_animal_connection import (
    FeedComponentType,
)


def add_ndf_constraints(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
) -> None:
    """
    Adiciona os limites mínimo e máximo de FDN da dieta.

    Referências:
    - RationOptimizer.NDF_constraint_lower()
    - RationOptimizer.NDF_constraint_upper()
    """

    # Matéria seca total da dieta.
    total_dmi = pulp.lpSum(variables)

    # Soma ponderada dos percentuais de FDN.
    weighted_ndf = pulp.lpSum(
        ration_config.NDF_list[i] * variables[i]
        for i in range(len(variables))
    )

    minimum_ndf = AnimalModuleConstants.MINIMUM_RATION_NDF
    maximum_ndf = AnimalModuleConstants.MAXIMUM_RATION_NDF

    # Restrição de FDN mínima.
    model += (
        weighted_ndf >= minimum_ndf * total_dmi,
        "NDF_Minimum",
    )

    # Restrição de FDN máxima.
    model += (
        weighted_ndf <= maximum_ndf * total_dmi,
        "NDF_Maximum",
    )


def add_forage_ndf_constraint(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
) -> None:
    """
    Adiciona o limite mínimo de FDN proveniente de forragens.

    Referência:
    RationOptimizer.forage_NDF_constraint()
    """

    total_dmi = pulp.lpSum(variables)

    # Considera apenas ingredientes classificados como forragens.
    forage_ndf = pulp.lpSum(
        feed.NDF * variables[i]
        for i, feed in enumerate(ration_config.feeds_used)
        if feed.feed_type == FeedComponentType.FORAGE
    )

    minimum_forage_ndf = (
        AnimalModuleConstants.MINIMUM_RATION_FORAGE_NDF
    )

    model += (
        forage_ndf >= minimum_forage_ndf * total_dmi,
        "Forage_NDF_Minimum",
    )