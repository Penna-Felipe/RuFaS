"""
Otimizador linear para formulação de dietas de menor custo.

Utiliza PuLP para a modelagem matemática e HiGHS para
a resolução do problema de programação linear.
"""

import pulp
import numpy as np

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationConfig,
    RationOptimizer,
)

from RUFAS.biophysical.animal.animal_module_constants import (
    AnimalModuleConstants,
)

from RUFAS.data_structures.feed_storage_to_animal_connection import (
    FeedComponentType,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    FeedInRation,
    NutritionSupplyCalculator,
)

from RUFAS.biophysical.animal.ration.linear.model import (
    build_model,
    build_base_model,
)

from RUFAS.biophysical.animal.ration.linear.nrc.model import (
    build_nrc_model,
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

from RUFAS.biophysical.animal.ration.linear.nrc.energy import (
    calculate_energy_coefficients,
    add_energy_constraints,
    add_total_energy_constraint,
    validate_energy_constraints,
)

from RUFAS.biophysical.animal.ration.linear.nrc.protein import (
    calculate_protein_coefficients,
    add_protein_constraints,
    evaluate_protein_approximation,
    validate_protein_constraints,
)

from RUFAS.biophysical.animal.ration.linear.validation import (
    validate_feed_bounds,
    validate_basic_constraints,
    validate_nonlinear_constraints,
    validate_solution,
)

from RUFAS.biophysical.animal.ration.linear.solver import (
    create_solver,
    solve_model,
)

from RUFAS.biophysical.animal.ration.linear.nrc.categories import (
    get_energy_cases,
)

class LinearRationOptimizer:
    """
    Otimizador linear de dietas alimentares.

    Reaproveita as exigências nutricionais, os preços,
    as propriedades dos alimentos e os limites de
    inclusão fornecidos pelo RuFaS.
    """

    def __init__(self) -> None:
        """Inicializa o otimizador linear."""

        self.solver = create_solver()

    @staticmethod
    def _build_model(
        ration_config: RationConfig,
    ) -> tuple[pulp.LpProblem, list[pulp.LpVariable]]:
        """
        Delega a construção do modelo ao módulo linear.model.
        """

        return build_model(ration_config)

    @staticmethod
    def _add_dmi_constraints(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
    ) -> None:
        """
        Delega as restrições de matéria seca
        ao módulo linear.constraints.dry_matter.
        """

        add_dmi_constraints(
            model,
            variables,
            ration_config,
        )

    @staticmethod
    def _add_ndf_constraints(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
    ) -> None:
        """Delega as restrições de FDN."""

        add_ndf_constraints(
            model,
            variables,
            ration_config,
        )

    @staticmethod
    def _add_forage_ndf_constraint(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
    ) -> None:
        """Delega a restrição de FDN de forragens."""

        add_forage_ndf_constraint(
            model,
            variables,
            ration_config,
        )

    @staticmethod
    def _add_fat_constraint(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
    ) -> None:
        """Delega a restrição de gordura."""

        add_fat_constraint(
            model,
            variables,
            ration_config,
        )

    @staticmethod
    def _add_mineral_constraints(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
    ) -> None:
        """Delega as restrições de cálcio e fósforo."""

        add_mineral_constraints(
            model,
            variables,
            ration_config,
        )
    
    @staticmethod
    def _calculate_energy_coefficients(
        ration_config: RationConfig,
        reference_quantities: dict[int, float],
    ) -> tuple[list[float], list[float], list[float]]:
        """Delega o cálculo dos coeficientes energéticos NRC."""

        return calculate_energy_coefficients(
            ration_config,
            reference_quantities,
        )

    @staticmethod
    def _add_energy_constraints(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
        energy_coefficients: tuple[
            list[float],
            list[float],
            list[float],
        ],
    ) -> None:
        """Delega as restrições energéticas individuais."""

        add_energy_constraints(
            model,
            variables,
            ration_config,
            energy_coefficients,
        )

    @staticmethod
    def _add_total_energy_constraint(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
        energy_coefficients: tuple[
            list[float],
            list[float],
            list[float],
        ],
        energy_case: str,
    ) -> None:
        """Delega a restrição de energia total."""

        add_total_energy_constraint(
            model,
            variables,
            ration_config,
            energy_coefficients,
            energy_case,
        )

    @staticmethod
    def _validate_energy_constraints(
        ration_config: RationConfig,
        quantities: dict[int, float],
        tolerance: float = 1e-6,
    ) -> tuple[bool, dict[str, float]]:
        """Delega a validação energética NRC."""

        return validate_energy_constraints(
            ration_config,
            quantities,
            tolerance,
        )
    @staticmethod
    def _calculate_protein_coefficients(
        ration_config: RationConfig,
        reference_quantities: dict[int, float],
    ) -> tuple[list[float], list[float], list[float], list[float]]:
        """Delega o cálculo dos coeficientes proteicos NRC."""

        return calculate_protein_coefficients(
            ration_config,
            reference_quantities,
        )

    @staticmethod
    def _add_protein_constraints(
        model: pulp.LpProblem,
        variables: list[pulp.LpVariable],
        ration_config: RationConfig,
        protein_coefficients: tuple[
            list[float], list[float], list[float], list[float]
        ],
        protein_case: str,
    ) -> None:
        """Delega a construção das restrições proteicas."""

        add_protein_constraints(
            model,
            variables,
            ration_config,
            protein_coefficients,
            protein_case,
        )

    @staticmethod
    def _validate_protein_constraints(
        ration_config: RationConfig,
        quantities: dict[int, float],
        tolerance: float = 1e-6,
    ) -> tuple[bool, dict[str, float]]:
        """Delega a validação proteica NRC."""

        return validate_protein_constraints(
            ration_config,
            quantities,
            tolerance,
        )

    @staticmethod
    def _validate_basic_constraints(
        ration_config: RationConfig,
        quantities: dict[int, float],
        tolerance: float = 1e-6,
    ) -> tuple[bool, dict[str, float]]:

        return validate_basic_constraints(
            ration_config,
            quantities,
            tolerance,
        )

    @staticmethod
    def _validate_feed_bounds(
        ration_config: RationConfig,
        quantities: dict[int, float],
        tolerance: float = 1e-6,
    ) -> tuple[bool, dict[str, float]]:
        """Delega a validação dos limites dos ingredientes."""

        return validate_feed_bounds(
            ration_config,
            quantities,
            tolerance,
        )
    
    @staticmethod
    def _round_quantities(
        quantities: dict[int, float],
        decimals: int = 6,
    ) -> dict[int, float]:
        """
        Arredonda as quantidades dos ingredientes.

        Mantém o padrão de seis casas decimais
        utilizado na construção da dieta original
        do RuFaS.

        As quantidades são expressas em kg
        de matéria seca por animal/dia.
        """

        if decimals < 0:
            raise ValueError(
                "O número de casas decimais "
                "deve ser não negativo."
            )

        return {
            feed_id: round(float(quantity), decimals)
            for feed_id, quantity in quantities.items()
        }

    @staticmethod
    def _calculate_ration_cost(
        ration_config: RationConfig,
        quantities: dict[int, float],
    ) -> float:
        """
        Calcula o custo de uma dieta a partir
        das quantidades efetivamente fornecidas.

        Reutiliza a mesma função objetivo
        do RationOptimizer original.
        """

        decision_vector = np.array([
            quantities[feed.rufas_id]
            for feed in ration_config.feeds_used
        ], dtype=float)

        return float(
            RationOptimizer.objective(
                decision_vector,
                ration_config,
            )
        )

    def _solve_energy_case(
        self,
        ration_config: RationConfig,
        reference_quantities: dict[int, float],
        energy_case: str,
        max_iterations: int = 20,
        tolerance: float = 1e-6,
    ) -> dict:
        """
        Resolve iterativamente um caso energético NRC.

        A cada iteração:
        1. Calcula os coeficientes nutricionais.
        2. Constrói e resolve um problema linear.
        3. Valida a dieta pelas equações originais.
        4. Atualiza a referência caso necessário.

        Não utiliza o solver não linear SLSQP.
        """

        # Valida o limite de iterações.
        if max_iterations < 1:
            raise ValueError(
                "O limite de iterações deve ser positivo."
            )

        # Copia a referência para preservar a dieta original.
        current_reference = reference_quantities.copy()

        # Armazena o histórico das resoluções.
        history = []

        for iteration in range(1, max_iterations + 1):

            # 1. Calcula os coeficientes energéticos
            # utilizando a dieta de referência atual.
            coefficients = self._calculate_energy_coefficients(
                ration_config,
                current_reference,
            )

            # 2. Constrói o modelo linear básico.
            model, variables = self._build_base_model(
                ration_config
            )

            # 3. Adiciona as restrições energéticas individuais.
            self._add_energy_constraints(
                model,
                variables,
                ration_config,
                coefficients,
            )

            # 4. Adiciona o caso específico de energia total.
            self._add_total_energy_constraint(
                model,
                variables,
                ration_config,
                coefficients,
                energy_case,
            )

            solution = solve_model(
            model=model,
            variables=variables,
            ration_config=ration_config,
            solver=self.solver,
            )

            solver_status = solution["status"]

            # Verifica o resultado do problema linear.
            if solver_status != "Optimal":

                return {
                    "status": "NoValidatedSolution",
                    "solver_status": solver_status,
                    "case": energy_case,
                    "quantities": {},
                    "cost": None,
                    "iterations": iteration,
                    "history": history,
                }

            quantities = solution["quantities"]
            cost = solution["cost"]

            # 7. Valida pelas equações originais do RuFaS.
            feasible, margins = (
                self._validate_energy_constraints(
                    ration_config,
                    quantities,
                    tolerance,
                )
            )

            # Registra os resultados da iteração.
            history.append({
                "iteration": iteration,
                "cost": cost,
                "quantities": quantities.copy(),
                "margins": margins.copy(),
                "feasible": feasible,
            })

            # 8. Encerra caso a dieta seja aprovada.
            if feasible:

                return {
                    "status": "EnergyFeasible",
                    "solver_status": solver_status,
                    "case": energy_case,
                    "quantities": quantities,
                    "cost": cost,
                    "iterations": iteration,
                    "margins": margins,
                    "history": history,
                }

            # 9. Utiliza a solução encontrada como
            # nova dieta de referência.
            current_reference = quantities.copy()

        # Nenhuma solução foi aprovada dentro
        # do limite de iterações.
        return {
            "status": "IterationLimit",
            "solver_status": solver_status,
            "case": energy_case,
            "quantities": {},
            "cost": None,
            "iterations": max_iterations,
            "history": history,
        }
    
    def optimize_with_energy(
        self,
        ration_config: RationConfig,
        max_iterations: int = 20,
        tolerance: float = 1e-6,
    ) -> dict:
        """
        Resolve o problema linear aproximado de
        formulação nutricional considerando energia.

        Utiliza uma dieta inicial de referência e
        resolve independentemente os três casos
        da restrição de energia total.

        Seleciona a dieta de menor custo entre
        aquelas aprovadas pelas equações energéticas
        originais do RuFaS.

        Nesta etapa, ainda não considera as
        restrições de proteína metabolizável.
        """

        # Valida os parâmetros do algoritmo.
        if max_iterations < 1:
            raise ValueError(
                "O limite de iterações deve ser positivo."
            )

        if not np.isfinite(tolerance) or tolerance < 0:
            raise ValueError(
                "A tolerância deve ser finita e não negativa."
            )

        # 1. Gera uma dieta de referência inicial.
        #
        # Utiliza o modelo básico, que contém as
        # oito restrições nutricionais lineares.
        reference_result = self.optimize(
            ration_config
        )

        # Verifica se foi possível gerar a referência.
        if reference_result["status"] != "Optimal":

            return {
                "status": "ReferenceFailed",
                "quantities": {},
                "cost": None,
                "reference": reference_result,
                "cases": [],
                "total_iterations": 0,
            }

        # Recupera a composição da referência.
        reference_quantities = (
            reference_result["quantities"]
        )

        # 2. Define os três casos energéticos.
        energy_cases = get_energy_cases(
        ration_config.animal_combination
        )

        # Armazena os resultados de todos os casos.
        case_results = []

        # 3. Resolve cada caso independentemente.
        for energy_case in energy_cases:

            case_result = self._solve_energy_case(
                ration_config=ration_config,
                reference_quantities=reference_quantities,
                energy_case=energy_case,
                max_iterations=max_iterations,
                tolerance=tolerance,
            )

            case_results.append(case_result)

        # 4. Calcula o número total de iterações.
        total_iterations = sum(
            case_result["iterations"]
            for case_result in case_results
        )

        # 5. Filtra somente as soluções aprovadas
        # pela validação energética original.
        feasible_results = [
            case_result
            for case_result in case_results
            if case_result["status"] == "EnergyFeasible"
        ]

        # Verifica se pelo menos uma dieta foi aprovada.
        if not feasible_results:

            return {
                "status": "NoValidatedSolution",
                "quantities": {},
                "cost": None,
                "reference": reference_result,
                "cases": case_results,
                "total_iterations": total_iterations,
            }

        # 6. Seleciona a dieta aprovada de menor custo.
        best_result = min(
            feasible_results,
            key=lambda case_result: case_result["cost"],
        )

        # 7. Retorna o resultado da otimização.
        return {
            "status": "EnergyFeasible",
            "solver_status": best_result["solver_status"],
            "case": best_result["case"],
            "quantities": best_result["quantities"],
            "cost": best_result["cost"],
            "margins": best_result["margins"],
            "iterations": best_result["iterations"],
            "total_iterations": total_iterations,
            "reference": reference_result,
            "cases": case_results,
        }

    def _build_nrc_model(
    self,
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
        """Constrói o modelo linear NRC completo."""

        return build_nrc_model(
            ration_config,
            reference_quantities,
            energy_case,
            protein_case,
            protein_coefficients=protein_coefficients,
    )

    def _validate_nonlinear_constraints(
        self,
        ration_config: RationConfig,
        quantities: dict[int, float],
        energy_tolerance: float = 1e-6,
        protein_tolerance: float = 1e-6,
    ) -> tuple[bool, dict[str, float]]:

        return validate_nonlinear_constraints(
            ration_config,
            quantities,
            energy_tolerance,
            protein_tolerance,
        )
    
    def _solve_nrc_case(
        self,
        ration_config: RationConfig,
        reference_quantities: dict[int, float],
        energy_case: str,
        protein_case: str,
        max_iterations: int = 20,
        energy_tolerance: float = 1e-6,
        protein_tolerance: float = 1e-6,
        refinement_iterations: int = 3,
    ) -> dict:
        """
        Resolve uma combinação energética e proteica NRC.

        Utiliza programação linear sequencial com refinamento
        após encontrar a primeira solução viável.

        Preserva a solução validada de menor custo encontrada,
        sem garantia de ótimo global do problema não linear.
        """

        # Valida os parâmetros do algoritmo.
        if max_iterations < 1:
            raise ValueError(
                "O número máximo de iterações deve ser positivo."
            )

        if refinement_iterations < 0:
            raise ValueError(
                "O número de refinamentos deve ser não negativo."
            )

        for tolerance in (
            energy_tolerance,
            protein_tolerance,
        ):
            if not np.isfinite(tolerance) or tolerance < 0:
                raise ValueError(
                    "As tolerâncias devem ser "
                    "finitas e não negativas."
                )

        # Inicializa a referência nutricional.
        current_reference = reference_quantities.copy()

        # Histórico das iterações.
        history = []

        # Armazena a melhor solução viável encontrada.
        best_solution = None

        # Identifica quando encontramos a primeira dieta viável.
        first_feasible_iteration = None

        for iteration in range(1, max_iterations + 1):

            # 1. Calcula os coeficientes proteicos.
            protein_coefficients = calculate_protein_coefficients(
                ration_config,
                current_reference,
            )

            # 2. Avalia a aproximação na referência.
            reference_protein_diagnostic = (
                evaluate_protein_approximation(
                    ration_config=ration_config,
                    quantities=current_reference,
                    protein_coefficients=protein_coefficients,
                )
            )

            # 3. Constrói o problema linear.
            model, variables = self._build_nrc_model(
                ration_config,
                current_reference,
                energy_case,
                protein_case,
                protein_coefficients=protein_coefficients,
            )

            # 4. Resolve o problema linear.
            solution = solve_model(
                model=model,
                variables=variables,
                ration_config=ration_config,
                solver=self.solver,
            )

            solver_status = solution["status"]

            # Caso não exista solução ótima para o LP atual.
            if solver_status != "Optimal":

                history.append({
                    "iteration": iteration,
                    "solver_status": solver_status,
                    "reference": current_reference.copy(),
                    "quantities": {},
                    "cost": None,
                    "margins": {},
                    "feasible": False,
                    "reference_protein_diagnostic": (
                        reference_protein_diagnostic
                    ),
                })

                # Encerra o caso, preservando uma eventual
                # solução viável encontrada anteriormente.
                break

            # 5. Recupera a solução encontrada.
            quantities = solution["quantities"]
            cost = solution["cost"]

            # 6. Avalia a aproximação proteica na candidata.
            candidate_protein_diagnostic = (
                evaluate_protein_approximation(
                    ration_config=ration_config,
                    quantities=quantities,
                    protein_coefficients=protein_coefficients,
                )
            )

            # 7. Valida pelas equações originais do RuFaS.
            feasible, margins = self._validate_solution(
                ration_config=ration_config,
                quantities=quantities,
                basic_tolerance=1e-6,
                energy_tolerance=energy_tolerance,
                protein_tolerance=protein_tolerance,
                bounds_tolerance=1e-6,
            )

            # 8. Registra a iteração.
            history.append({
                "iteration": iteration,
                "solver_status": solver_status,
                "reference": current_reference.copy(),
                "quantities": quantities.copy(),
                "cost": cost,
                "margins": margins.copy(),
                "feasible": feasible,
                "reference_protein_diagnostic": (
                    reference_protein_diagnostic
                ),
                "candidate_protein_diagnostic": (
                    candidate_protein_diagnostic
                ),
            })

            # 9. Verifica se a dieta é viável.
            if feasible:

                # Registra a primeira solução aprovada.
                if first_feasible_iteration is None:
                    first_feasible_iteration = iteration

                # Atualiza somente quando encontrar
                # uma dieta viável de menor custo.
                if (
                    best_solution is None
                    or cost < best_solution["cost"]
                ):
                    best_solution = {
                        "solver_status": solver_status,
                        "quantities": quantities.copy(),
                        "cost": cost,
                        "margins": margins.copy(),
                        "iteration": iteration,
                    }

            # Diagnóstico temporário do refinamento.
            best_cost = (
                best_solution["cost"]
                if best_solution is not None
                else None
            )

            print(
                f"\n--- REFINAMENTO NRC ---\n"
                f"Caso energetico: {energy_case}\n"
                f"Caso proteico: {protein_case}\n"
                f"Iteracao: {iteration}\n"
                f"Custo candidato: {cost:.8f}\n"
                f"Viavel: {feasible}\n"
                f"Melhor custo: {best_cost}\n"
                f"Erro proteico: "
                f"{candidate_protein_diagnostic['approximation_error']:.8f} g"
            )

            # 10. Verifica o orçamento de refinamento.
            if first_feasible_iteration is not None:

                refinements_done = (
                    iteration - first_feasible_iteration
                )

                if refinements_done >= refinement_iterations:
                    break

            # 11. Atualiza a referência nutricional,
            # mesmo quando a dieta encontrada for viável.
            current_reference = quantities.copy()

        # 12. Retorna a melhor solução viável encontrada.
        if best_solution is not None:

            return {
                "status": "NutrientFeasible",
                "solver_status": best_solution["solver_status"],
                "energy_case": energy_case,
                "protein_case": protein_case,
                "quantities": best_solution["quantities"],
                "cost": best_solution["cost"],
                "margins": best_solution["margins"],
                "iterations": iteration,
                "first_feasible_iteration": first_feasible_iteration,
                "best_iteration": best_solution["iteration"],
                "history": history,
            }

        # Nenhuma dieta foi aprovada.
        return {
            "status": (
                "NoValidatedSolution"
                if solver_status != "Optimal"
                else "IterationLimit"
            ),
            "solver_status": solver_status,
            "energy_case": energy_case,
            "protein_case": protein_case,
            "quantities": {},
            "cost": None,
            "iterations": iteration,
            "history": history,
        }

    def _validate_solution(
        self,
        ration_config: RationConfig,
        quantities: dict[int, float],
        basic_tolerance: float = 1e-6,
        energy_tolerance: float = 1e-6,
        protein_tolerance: float = 1e-6,
        bounds_tolerance: float = 1e-6,
    ) -> tuple[bool, dict[str, float]]:

        return validate_solution(
            ration_config,
            quantities,
            basic_tolerance,
            energy_tolerance,
            protein_tolerance,
            bounds_tolerance,
        )

    def optimize_nrc(
        self,
        ration_config: RationConfig,
        max_iterations: int = 20,
        energy_tolerance: float = 1e-6,
        protein_tolerance: float = 1e-6,
    ) -> dict:
        """
        Executa a otimização nutricional NRC por programação
        linear sequencial.

        Seleciona a dieta validada de menor custo entre
        os seis casos avaliados, sem garantir o ótimo global
        do problema não linear original.
        """

        # Validação dos parâmetros.
        if max_iterations < 1:
            raise ValueError(
                "O número máximo de iterações deve ser positivo."
            )

        for tolerance in (energy_tolerance, protein_tolerance):
            if not np.isfinite(tolerance) or tolerance < 0:
                raise ValueError(
                    "As tolerâncias devem ser finitas e não negativas."
                )

        # Gera a dieta inicial de referência.
        reference_result = self.optimize(ration_config)

        if reference_result["status"] != "Optimal":
            return {
                "status": "ReferenceFailed",
                "quantities": {},
                "cost": None,
                "reference": reference_result,
                "cases": [],
                "total_iterations": 0,
                "total_lp_solves": 1,
            }

        reference_quantities = reference_result["quantities"]

        energy_cases = get_energy_cases(
        ration_config.animal_combination
        )
        protein_cases = ("tdn", "rdp")

        case_results = []

        # Resolve as seis combinações de energia e proteína.
        for energy_case in energy_cases:
            for protein_case in protein_cases:

                result = self._solve_nrc_case(
                    ration_config=ration_config,
                    reference_quantities=reference_quantities,
                    energy_case=energy_case,
                    protein_case=protein_case,
                    max_iterations=max_iterations,
                    energy_tolerance=energy_tolerance,
                    protein_tolerance=protein_tolerance,
                )

                case_results.append(result)

        # Contabiliza as resoluções realizadas.
        total_iterations = sum(
            result["iterations"]
            for result in case_results
        )

        total_lp_solves = 1 + total_iterations

        # Informações comuns aos resultados.
        summary = {
            "reference": reference_result,
            "cases": case_results,
            "total_iterations": total_iterations,
            "total_lp_solves": total_lp_solves,
        }

        # Seleciona somente as dietas nutricionalmente viáveis.
        feasible_results = [
            result
            for result in case_results
            if result["status"] == "NutrientFeasible"
        ]

        if not feasible_results:
            return {
                "status": "NoValidatedSolution",
                "quantities": {},
                "cost": None,
                **summary,
            }

        # Seleciona a dieta aprovada de menor custo.
        best_result = min(
            feasible_results,
            key=lambda result: result["cost"],
        )

        return {
            "status": "NutrientFeasible",
            "solver_status": best_result["solver_status"],
            "energy_case": best_result["energy_case"],
            "protein_case": best_result["protein_case"],
            "quantities": best_result["quantities"],
            "cost": best_result["cost"],
            "margins": best_result["margins"],
            "iterations": best_result["iterations"],
            **summary,
        }
    
    def _build_base_model(
        self,
        ration_config: RationConfig,
    ) -> tuple[pulp.LpProblem, list[pulp.LpVariable]]:
        """Constrói o modelo linear básico."""

        return build_base_model(ration_config)

    def optimize(
        self,
        ration_config: RationConfig,
    ) -> dict:
        """Resolve o modelo linear básico."""

        model, variables = self._build_base_model(
            ration_config
        )

        return solve_model(
            model=model,
            variables=variables,
            ration_config=ration_config,
            solver=self.solver,
        )