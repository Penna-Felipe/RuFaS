"""Interface de resolução dos problemas de programação linear."""

import pulp

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
)


def create_solver() -> pulp.HiGHS:
    """Inicializa o solver HiGHS."""

    return pulp.HiGHS(msg=False)


def solve_model(
    model: pulp.LpProblem,
    variables: list[pulp.LpVariable],
    ration_config: RationConfig,
    solver: pulp.LpSolver,
) -> dict:
    """
    Resolve um problema linear e recupera sua solução.

    As quantidades são mantidas sem arredondamento.
    """

    status = model.solve(solver)

    solver_status = pulp.LpStatus[status]

    # Não retorna dietas de problemas sem solução ótima.
    if status != pulp.LpStatusOptimal:
        return {
            "status": solver_status,
            "quantities": {},
            "cost": None,
        }

    # Recupera as quantidades na ordem dos ingredientes.
    quantities = {
        feed.rufas_id: float(variables[i].varValue)
        for i, feed in enumerate(ration_config.feeds_used)
    }

    cost = float(pulp.value(model.objective))

    return {
        "status": solver_status,
        "quantities": quantities,
        "cost": cost,
    }