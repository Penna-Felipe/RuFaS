"""Construção do modelo linear de formulação de dietas."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)

from RUFAS.biophysical.animal.ration.linear.constraints.dry_matter import (
    add_dmi_constraints,
)

from RUFAS.biophysical.animal.ration.linear.constraints.fiber import (
    add_ndf_constraints,
    add_forage_ndf_constraint,
)

from RUFAS.biophysical.animal.ration.linear.constraints.fat import (
    add_fat_constraint,
)

from RUFAS.biophysical.animal.ration.linear.constraints.minerals import (
    add_mineral_constraints,
)


def build_model(
    ration_config: RationConfig,
) -> tuple[pulp.LpProblem, list[pulp.LpVariable]]:
    """
    Constrói o problema de otimização de menor custo.

    Cada variável representa a quantidade de matéria seca
    de um ingrediente, em kg por animal por dia.

    Retorna o modelo PuLP e suas variáveis de decisão.
    """

    # Cria um problema de minimização.
    model = pulp.LpProblem(
        "Linear_Ration_Optimization",
        pulp.LpMinimize,
    )

    # Cria uma variável para cada ingrediente disponível.
    variables = [
        pulp.LpVariable(
            name=f"feed_{feed.rufas_id}",
            lowBound=ration_config.feed_minimum_list[i],
            upBound=ration_config.feed_maximum_list[i],
            cat=pulp.LpContinuous,
        )
        for i, feed in enumerate(ration_config.feeds_used)
    ]

    # Função objetivo: minimizar o custo total da dieta.
    model += pulp.lpSum(
        ration_config.price_list[i] * variables[i]
        for i in range(len(variables))
    ), "Total_Feed_Cost"

    return model, variables

def build_base_model(
    ration_config: RationConfig,
) -> tuple[pulp.LpProblem, list[pulp.LpVariable]]:
    """
    Constrói o modelo linear com as restrições nutricionais
    que não dependem de uma dieta de referência.
    """

    model, variables = build_model(ration_config)

    add_dmi_constraints(model, variables, ration_config)

    add_ndf_constraints(model, variables, ration_config)

    add_forage_ndf_constraint(model, variables, ration_config)

    add_fat_constraint(model, variables, ration_config)

    add_mineral_constraints(model, variables, ration_config)

    return model, variables