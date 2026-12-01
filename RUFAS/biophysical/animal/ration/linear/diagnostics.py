"""Diagnóstico de soluções não aprovadas pelo otimizador linear."""

from math import isfinite


def select_diagnostic_candidate(result: dict) -> dict | None:
    """
    Seleciona uma dieta candidata para diagnóstico.

    Prioriza as soluções com menor quantidade de
    restrições violadas.

    Não representa uma solução nutricionalmente aprovada.
    """

    candidates = []

    for case in result.get("cases", []):

        for iteration in case.get("history", []):

            quantities = iteration.get("quantities")
            margins = iteration.get("margins")
            cost = iteration.get("cost")

            # Ignora iterações sem uma solução utilizável.
            if not quantities or not margins or cost is None:
                continue

            if not isfinite(cost):
                continue

            if not all(isfinite(v) for v in quantities.values()):
                continue

            if not all(isfinite(v) for v in margins.values()):
                continue

            candidates.append(iteration)

    if not candidates:
        return None

    def candidate_score(candidate):

        violations = sum(
            margin < -1e-6
            for margin in candidate["margins"].values()
        )

        return violations, candidate["cost"]

    return min(candidates, key=candidate_score)