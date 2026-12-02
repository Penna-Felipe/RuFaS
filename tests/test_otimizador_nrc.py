import csv
import numpy as np
import pulp

from pathlib import Path
from types import SimpleNamespace

from RUFAS.biophysical.animal.ration.otimizador_alimentar_linear import (
    LinearRationOptimizer,
)

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationOptimizer,
)

from RUFAS.data_structures.feed_storage_to_animal_connection import (
    FeedComponentType,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    FeedInRation,
    NutritionSupplyCalculator,
)

from RUFAS.biophysical.animal.data_types.animal_combination import (
    AnimalCombination,
)

project_root = Path(__file__).resolve().parents[1]

feed_path = (
    project_root
    / "input"
    / "data"
    / "feed"
    / "NRC_comp.csv"
)

# Ingredientes disponíveis no experimento.
selected_ids = [18, 44, 50, 167, 230, 231]

feed_records = {}

with feed_path.open(
    mode="r",
    encoding="utf-8-sig",
    newline="",
) as file:

    reader = csv.DictReader(file)

    for row in reader:

        feed_id = int(row["rufas_id"])

        if feed_id in selected_ids:

            feed_records[feed_id] = row

assert set(feed_records) == set(selected_ids)

feeds = []

for feed_id in selected_ids:

    row = feed_records[feed_id]

    feed = SimpleNamespace(

        rufas_id=feed_id,

        feed_type=FeedComponentType(
            row["feed_type"]
        ),

        # Composição nutricional.
        CP=float(row["CP"]),
        NDF=float(row["NDF"]),
        EE=float(row["EE"]),
        TDN=float(row["TDN"]),
        DE=float(row["DE"]),

        # Frações proteicas.
        N_A=float(row["N_A"]),
        N_B=float(row["N_B"]),
        N_C=float(row["N_C"]),

        Kd=float(row["Kd"]),
        dRUP=float(row["dRUP"]),

        # Composição mineral.
        calcium=float(row["calcium"]),
        phosphorus=float(row["phosphorus"]),

        # Limites da biblioteca.
        limit=float(row["limit"]),
        lower_limit=float(row["lower_limit"]),

        # Matéria seca.
        DM=float(row["DM"]),

        # Classificações.
        is_fat=(
            row["is_fat"].strip().upper()
            == "TRUE"
        ),

        is_wetforage=(
            row["is_wetforage"].strip().upper()
            == "TRUE"
        ),
    )

    feeds.append(feed)

# Preços experimentais por kg de matéria seca.
prices = {
    18: 0.8,
    44: 1.0,
    50: 0.6,
    167: 2.6,
    230: 1.5,
    231: 4.0,
}

# Limites experimentais de fornecimento.
minimum_quantities = {
    18: 0.0,
    44: 0.0,
    50: 5.0,
    167: 0.0,
    230: 0.0,
    231: 0.0,
}

maximum_quantities = {
    18: 10.0,
    44: 10.0,
    50: 15.0,
    167: 8.0,
    230: 0.20,
    231: 0.30,
}

ration_config = SimpleNamespace(

    feeds_used=feeds,

    price_list=[
        prices[feed.rufas_id]
        for feed in feeds
    ],

    feed_minimum_list=[
        minimum_quantities[feed.rufas_id]
        for feed in feeds
    ],

    feed_maximum_list=[
        maximum_quantities[feed.rufas_id]
        for feed in feeds
    ],

    NDF_list=[feed.NDF for feed in feeds],

    EE_list=[feed.EE for feed in feeds],

    TDN_list=[feed.TDN for feed in feeds],

    # Exigências iniciais.
    initial_dry_matter_requirement=20.0,
    initial_protein_requirement=2000.0,

    # Tolerância de matéria seca.
    dmi_constraint_fraction=0.30,

    # Peso corporal médio.
    pen_average_body_weight=600.0,

    animal_combination=AnimalCombination.LAC_COW,

    animal_requirements=SimpleNamespace(

        dry_matter=20.0,

        metabolizable_protein=1800.0,

        calcium=35.0,

        phosphorus=35.0,

        process_based_phosphorus=35.0,

        maintenance_energy=9.0,

        activity_energy=1.0,

        lactation_energy=15.0,

        pregnancy_energy=0.5,

        growth_energy=1.0,

        total_energy_requirement=26.5,
    ),
)

optimizer = LinearRationOptimizer()

tolerance = 1e-6

print("\n--- VALIDAÇÃO DOS SUPLEMENTOS MINERAIS ---")

expected_mineral_coefficients = {
    230: (374.205, 0.0),
    231: (209.0, 154.4),
}

for feed in feeds:

    if feed.rufas_id not in (230, 231):
        continue

    unit_feed = FeedInRation(
        amount=1.0,
        info=feed,
    )

    calcium = (
        NutritionSupplyCalculator
        .calculate_calcium_supply([unit_feed])
    )

    phosphorus = (
        NutritionSupplyCalculator
        .calculate_phosphorus_supply([unit_feed])
    )

    expected_ca, expected_p = (
        expected_mineral_coefficients[feed.rufas_id]
    )

    print("\nIngrediente:", feed.rufas_id)
    print("Cálcio:", calcium)
    print("Fósforo:", phosphorus)

    assert abs(calcium - expected_ca) <= tolerance

    assert abs(phosphorus - expected_p) <= tolerance

print("\nCoeficientes minerais aprovados!")

print("\n--- DIETA DE REFERÊNCIA NRC ---")

reference_result = optimizer.optimize(
    ration_config
)

print("Status:", reference_result["status"])

assert reference_result["status"] == "Optimal"

reference_quantities = reference_result["quantities"]

print("Quantidades:", reference_quantities)

print(
    "Matéria seca:",
    sum(reference_quantities.values()),
)

print("Custo:", reference_result["cost"])

print("\n--- VALIDAÇÃO DOS COEFICIENTES NRC ---")

energy_coefficients = (
    optimizer._calculate_energy_coefficients(
        ration_config,
        reference_quantities,
    )
)

protein_coefficients = (
    optimizer._calculate_protein_coefficients(
        ration_config,
        reference_quantities,
    )
)

# Verifica se todos os coeficientes são finitos.
assert np.all(np.isfinite(energy_coefficients))

assert np.all(np.isfinite(protein_coefficients))

for i, feed in enumerate(feeds):

    if feed.rufas_id not in (230, 231):
        continue

    print("\nIngrediente:", feed.rufas_id)

    mineral_energy = [
        coefficients[i]
        for coefficients in energy_coefficients
    ]

    mineral_protein = [
        coefficients[i]
        for coefficients in protein_coefficients
    ]

    print("Coeficientes energéticos:", mineral_energy)

    print("Coeficientes proteicos:", mineral_protein)

    assert np.allclose(
        mineral_energy,
        [0.0, 0.0, 0.0],
        atol=tolerance,
        rtol=0,
    )

    assert np.allclose(
        mineral_protein,
        [0.0, 0.0, 0.0, 4.72],
        atol=tolerance,
        rtol=0,
    )

print("\nCoeficientes NRC dos minerais aprovados!")

print("\n--- OTIMIZAÇÃO CONJUNTA NRC ---")

energy_cases = (
    "maintenance",
    "lactation",
    "growth",
)

protein_cases = (
    "tdn",
    "rdp",
)

nrc_results = []

for energy_case in energy_cases:

    for protein_case in protein_cases:

        print(
            f"\n--- CASO: "
            f"{energy_case} / {protein_case} ---"
        )

        # Constrói o LP completo.
        model, variables = optimizer._build_nrc_model(
            ration_config,
            reference_quantities,
            energy_case,
            protein_case,
        )

        assert len(model.constraints) == 15

        # Resolve o problema linear.
        status = model.solve(optimizer.solver)

        solver_status = pulp.LpStatus[status]

        print("Status:", solver_status)

        result = {
            "energy_case": energy_case,
            "protein_case": protein_case,
            "status": solver_status,
            "quantities": {},
            "cost": None,
            "margins": {},
            "feasible": False,
        }

        if status == pulp.LpStatusOptimal:

            quantities = {
                feed.rufas_id: float(
                    variables[i].varValue
                )
                for i, feed in enumerate(feeds)
            }

            cost = float(
                pulp.value(model.objective)
            )

            # Valida energia e proteína utilizando
            # as equações originais do RuFaS.
            feasible, margins = (
                optimizer._validate_nonlinear_constraints(
                    ration_config,
                    quantities,
                )
            )

            print("Quantidades:", quantities)

            print(
                "Matéria seca:",
                sum(quantities.values()),
            )

            print("Custo:", cost)

            print("\nFolgas originais:")

            for name, margin in margins.items():

                print(f"{name}: {margin:.10f}")

            print(
                "Energia e proteína atendidas:",
                feasible,
            )

            result.update({
                "quantities": quantities,
                "cost": cost,
                "margins": margins,
                "feasible": feasible,
            })

        nrc_results.append(result)

print("\n--- COMPARAÇÃO DOS SEIS CASOS NRC ---")

assert len(nrc_results) == 6

for result in nrc_results:

    cost_text = (
        f"{result['cost']:.6f}"
        if result["cost"] is not None
        else "-"
    )

    print(
        f"Energia: {result['energy_case']:12} | "
        f"Proteína: {result['protein_case']:3} | "
        f"Status: {result['status']:10} | "
        f"Custo: {cost_text:10} | "
        f"Viável: {result['feasible']}"
    )

validated_results = [
    result
    for result in nrc_results
    if result["feasible"]
]

print(
    "\nCandidatos aprovados:",
    len(validated_results),
)

if validated_results:

    best_result = min(
        validated_results,
        key=lambda result: result["cost"],
    )

    print("\n--- MELHOR CANDIDATO NRC ---")

    print("Energia:", best_result["energy_case"])

    print("Proteína:", best_result["protein_case"])

    print("Custo:", best_result["cost"])

    print("Dieta:", best_result["quantities"])

    print("Folgas:", best_result["margins"])

else:

    print(
        "\nNenhum candidato passou na "
        "validação original de energia e proteína."
    )

print("\nExperimento NRC concluído!")

print("\n--- TESTE DA RESOLUÇÃO ITERATIVA NRC ---")

iterative_results = []

for energy_case in energy_cases:

    for protein_case in protein_cases:

        result = optimizer._solve_nrc_case(
            ration_config=ration_config,
            reference_quantities=reference_quantities,
            energy_case=energy_case,
            protein_case=protein_case,
            max_iterations=20,
            energy_tolerance=1e-6,
            protein_tolerance=1e-6,
        )

        iterative_results.append(result)

        print(
            f"\nCaso: "
            f"{energy_case} / {protein_case}"
        )

        print("Status:", result["status"])
        print("Solver:", result["solver_status"])
        print("Iterações:", result["iterations"])
        print("Custo:", result["cost"])

        if result["status"] == "NutrientFeasible":

            print("Dieta:", result["quantities"])
            print("Folgas:", result["margins"])

        print("\nHistórico:")

        for item in result["history"]:

            print(
                f"Iteração: {item['iteration']} | "
                f"Custo: {item['cost']} | "
                f"Viável: {item['feasible']}"
            )

print("\n--- VALIDAÇÃO DO ALGORITMO ITERATIVO ---")

assert len(iterative_results) == 6

for previous, current in zip(
    nrc_results,
    iterative_results,
):

    # Confirma que estamos comparando
    # a mesma combinação de casos.
    assert (
        previous["energy_case"]
        == current["energy_case"]
    )

    assert (
        previous["protein_case"]
        == current["protein_case"]
    )

    # Todos os candidatos deste cenário
    # foram aprovados na primeira resolução.
    assert current["status"] == "NutrientFeasible"

    assert current["iterations"] == 1

    # Compara os custos encontrados.
    assert abs(
        previous["cost"] - current["cost"]
    ) <= tolerance

    # Confirma a quantidade de registros.
    assert len(current["history"]) == 1

    # Confirma a aprovação da solução.
    assert current["history"][0]["feasible"]

    # Valida novamente a dieta retornada.
    feasible, margins = (
        optimizer._validate_nonlinear_constraints(
            ration_config,
            current["quantities"],
        )
    )

    assert feasible

print("Algoritmo iterativo NRC aprovado!")

print("\n--- MELHOR SOLUÇÃO ITERATIVA ---")

validated_results = [
    result
    for result in iterative_results
    if result["status"] == "NutrientFeasible"
]

assert validated_results

best_iterative_result = min(
    validated_results,
    key=lambda result: result["cost"],
)

total_iterations = sum(
    result["iterations"]
    for result in iterative_results
)

print(
    "Caso energético:",
    best_iterative_result["energy_case"],
)

print(
    "Regime proteico:",
    best_iterative_result["protein_case"],
)

print("Custo:", best_iterative_result["cost"])

print("Dieta:", best_iterative_result["quantities"])

print("Total de iterações:", total_iterations)

print(
    "Total de LPs no fluxo iterativo:",
    1 + total_iterations,
)

print("\nTeste iterativo concluído!")

print("\n--- TESTE DE SENSIBILIDADE NRC ---")

energy_requirements = [
    28.0,
    30.0,
    32.0,
]

protein_requirements = [
    1800.0,
    2000.0,
    2200.0,
]

sensitivity_results = []

for total_energy in energy_requirements:

    for minimum_protein in protein_requirements:

        # Copia a configuração nutricional original.
        test_config = SimpleNamespace(
            **vars(ration_config)
        )

        # Copia separadamente as exigências.
        test_config.animal_requirements = (
            SimpleNamespace(
                **vars(ration_config.animal_requirements)
            )
        )

        # Recupera as exigências copiadas.
        requirements = test_config.animal_requirements

        # Calcula a energia das demais funções.
        other_energy = (
            requirements.maintenance_energy
            + requirements.activity_energy
            + requirements.pregnancy_energy
            + requirements.growth_energy
        )

        # Ajusta a energia de lactação para manter
        # a consistência da exigência energética total.
        requirements.lactation_energy = (
            total_energy - other_energy
        )

        requirements.total_energy_requirement = (
            total_energy
        )

        # Modifica a exigência proteica atual.
        requirements.metabolizable_protein = (
            minimum_protein
        )

        print(
            f"\n--- ENERGIA: {total_energy} Mcal | "
            f"PROTEÍNA: {minimum_protein} g ---"
        )

        for energy_case in energy_cases:

            for protein_case in protein_cases:

                result = optimizer._solve_nrc_case(
                    ration_config=test_config,
                    reference_quantities=reference_quantities,
                    energy_case=energy_case,
                    protein_case=protein_case,
                    max_iterations=20,
                    energy_tolerance=1e-6,
                    protein_tolerance=1e-6,
                )

                # Armazena o cenário e seu resultado.
                sensitivity_results.append({
                    "total_energy": total_energy,
                    "minimum_protein": minimum_protein,
                    "config": test_config,
                    "result": result,
                })

                cost_text = (
                    f"{result['cost']:.6f}"
                    if result["cost"] is not None
                    else "-"
                )

                print(
                    f"{energy_case:12} / "
                    f"{protein_case:3} | "
                    f"{result['status']:20} | "
                    f"Iterações: {result['iterations']:2} | "
                    f"Custo: {cost_text}"
                )
print("\n--- RESUMO DA SENSIBILIDADE ---")

assert len(sensitivity_results) == 54

approved_results = [
    item
    for item in sensitivity_results
    if item["result"]["status"] == "NutrientFeasible"
]

multiple_iteration_results = [
    item
    for item in sensitivity_results
    if item["result"]["iterations"] > 1
]

converged_results = [
    item
    for item in multiple_iteration_results
    if item["result"]["status"] == "NutrientFeasible"
]

total_lp_solves = sum(
    item["result"]["iterations"]
    for item in sensitivity_results
)

print("Casos avaliados:", len(sensitivity_results))

print("Casos aprovados:", len(approved_results))

print(
    "Casos com múltiplas iterações:",
    len(multiple_iteration_results),
)

print(
    "Casos aprovados após atualização:",
    len(converged_results),
)

print("Total de LPs resolvidos:", total_lp_solves)

print("\n--- TESTE DO LIMITE DE ITERAÇÕES ---")

if converged_results:

    selected = converged_results[0]

    previous_result = selected["result"]

    limited_result = optimizer._solve_nrc_case(
        ration_config=selected["config"],
        reference_quantities=reference_quantities,
        energy_case=previous_result["energy_case"],
        protein_case=previous_result["protein_case"],
        max_iterations=1,
        energy_tolerance=1e-6,
        protein_tolerance=1e-6,
    )

    print("Status:", limited_result["status"])
    print("Iterações:", limited_result["iterations"])
    print("Dieta retornada:", limited_result["quantities"])

    assert limited_result["status"] == "IterationLimit"

    assert limited_result["iterations"] == 1

    assert limited_result["quantities"] == {}

    assert limited_result["cost"] is None

    print("Teste do limite de iterações aprovado!")

else:

    print(
        "Teste não executado: nenhum caso "
        "aprovado após múltiplas iterações."
    )

print("\n--- TESTE DO OPTIMIZE_NRC ---")

final_result = optimizer.optimize_nrc(
    ration_config=ration_config,
    max_iterations=20,
)

print("Status:", final_result["status"])
print("Custo:", final_result["cost"])
print("Dieta:", final_result["quantities"])

print(
    "Caso energético:",
    final_result["energy_case"],
)

print(
    "Regime proteico:",
    final_result["protein_case"],
)

print("Folgas:", final_result["margins"])

print(
    "Iterações da melhor solução:",
    final_result["iterations"],
)

print(
    "Total de iterações:",
    final_result["total_iterations"],
)

print(
    "Total de LPs:",
    final_result["total_lp_solves"],
)

# Verifica a aprovação nutricional.
assert final_result["status"] == "NutrientFeasible"

# Verifica se as seis combinações foram executadas.
assert len(final_result["cases"]) == 6

# Compara com o resultado anterior.
assert abs(
    final_result["cost"]
    - best_iterative_result["cost"]
) <= tolerance

# Neste cenário, todos os casos são aprovados
# na primeira iteração.
assert final_result["iterations"] == 1

assert final_result["total_iterations"] == 6

assert final_result["total_lp_solves"] == 7

print("\nTeste do optimize_nrc aprovado!")

print("\n--- TESTE DO OPTIMIZE_NRC ITERATIVO ---")

# Seleciona o cenário de 32 Mcal e 1800 g.
selected_scenario = [
    item
    for item in sensitivity_results
    if (
        item["total_energy"] == 32.0
        and item["minimum_protein"] == 1800.0
    )
]

assert len(selected_scenario) == 6

# Recupera a configuração desse cenário.
iterative_config = selected_scenario[0]["config"]

# Recupera os candidatos aprovados anteriormente.
previous_candidates = [
    item["result"]
    for item in selected_scenario
    if item["result"]["status"] == "NutrientFeasible"
]

assert previous_candidates

# Menor custo encontrado no estudo anterior.
expected_best = min(
    previous_candidates,
    key=lambda result: result["cost"],
)

# Executa o método principal.
iterative_final_result = optimizer.optimize_nrc(
    ration_config=iterative_config,
    max_iterations=20,
)

print("Status:", iterative_final_result["status"])
print("Custo:", iterative_final_result["cost"])

print(
    "Dieta:",
    iterative_final_result["quantities"],
)

print(
    "Caso energético:",
    iterative_final_result["energy_case"],
)

print(
    "Regime proteico:",
    iterative_final_result["protein_case"],
)

print(
    "Iterações da melhor solução:",
    iterative_final_result["iterations"],
)

print(
    "Total de LPs:",
    iterative_final_result["total_lp_solves"],
)

print("Folgas:", iterative_final_result["margins"])

assert (
    iterative_final_result["status"]
    == "NutrientFeasible"
)

assert len(iterative_final_result["cases"]) == 6

# Compara com o melhor candidato anterior.
assert abs(
    iterative_final_result["cost"]
    - expected_best["cost"]
) <= tolerance

# Confirma que a atualização foi necessária.
assert iterative_final_result["iterations"] > 1

# Verifica a contagem das resoluções.
expected_iterations = sum(
    item["result"]["iterations"]
    for item in selected_scenario
)

assert (
    iterative_final_result["total_iterations"]
    == expected_iterations
)

assert (
    iterative_final_result["total_lp_solves"]
    == expected_iterations + 1
)

print("\nTeste iterativo do optimize_nrc aprovado!")

print("\n--- TESTE DE REFERÊNCIA INVIÁVEL ---")

infeasible_config = SimpleNamespace(
    **vars(ration_config)
)

infeasible_config.animal_requirements = (
    SimpleNamespace(
        **vars(ration_config.animal_requirements)
    )
)

# Exigência artificialmente elevada.
infeasible_config.animal_requirements.dry_matter = 50.0

infeasible_result = optimizer.optimize_nrc(
    ration_config=infeasible_config,
)

print("Status:", infeasible_result["status"])
print("Dieta:", infeasible_result["quantities"])
print("Custo:", infeasible_result["cost"])

print(
    "Total de LPs:",
    infeasible_result["total_lp_solves"],
)

assert infeasible_result["status"] == "ReferenceFailed"

assert infeasible_result["quantities"] == {}

assert infeasible_result["cost"] is None

assert infeasible_result["cases"] == []

assert infeasible_result["total_iterations"] == 0

assert infeasible_result["total_lp_solves"] == 1

print("\nTeste de referência inviável aprovado!")

print("\n--- VALIDAÇÃO DOS LIMITES DOS INGREDIENTES ---")

feasible, margins = optimizer._validate_feed_bounds(
    ration_config,
    final_result["quantities"],
)

print("Viável:", feasible)

for name, margin in margins.items():
    print(f"{name}: {margin:.10f}")

assert feasible

# Dois limites para cada ingrediente.
assert len(margins) == 2 * len(feeds)

print("Limites dos ingredientes aprovados!")


# ------------------------------------------
# TESTE DE VIOLAÇÃO DO LIMITE INFERIOR
# ------------------------------------------

print("\n--- TESTE DO LIMITE INFERIOR ---")

invalid_quantities = final_result["quantities"].copy()

# A forragem de milho exige pelo menos 5 kg.
invalid_quantities[50] = 4.0

feasible, margins = optimizer._validate_feed_bounds(
    ration_config,
    invalid_quantities,
)

print("Viável:", feasible)
print("Folga:", margins["feed_50_lower"])

assert not feasible
assert margins["feed_50_lower"] == -1.0

print("Teste do limite inferior aprovado!")


# ------------------------------------------
# TESTE DE VIOLAÇÃO DO LIMITE SUPERIOR
# ------------------------------------------

print("\n--- TESTE DO LIMITE SUPERIOR ---")

invalid_quantities = final_result["quantities"].copy()

# A forragem de milho permite até 15 kg.
invalid_quantities[50] = 16.0

feasible, margins = optimizer._validate_feed_bounds(
    ration_config,
    invalid_quantities,
)

print("Viável:", feasible)
print("Folga:", margins["feed_50_upper"])

assert not feasible
assert margins["feed_50_upper"] == -1.0

print("Teste do limite superior aprovado!")


# ------------------------------------------
# TESTE DE INGREDIENTE AUSENTE
# ------------------------------------------

print("\n--- TESTE DE INGREDIENTE AUSENTE ---")

invalid_quantities = final_result["quantities"].copy()

del invalid_quantities[230]

feasible, margins = optimizer._validate_feed_bounds(
    ration_config,
    invalid_quantities,
)

print("Viável:", feasible)

assert not feasible

print("Teste de ingrediente ausente aprovado!")


# ------------------------------------------
# TESTE DE VALOR INVÁLIDO
# ------------------------------------------

print("\n--- TESTE DE VALOR NÃO FINITO ---")

invalid_quantities = final_result["quantities"].copy()

invalid_quantities[44] = float("nan")

feasible, margins = optimizer._validate_feed_bounds(
    ration_config,
    invalid_quantities,
)

print("Viável:", feasible)

assert not feasible

print("Teste de valor não finito aprovado!")

print("\nValidação dos ingredientes concluída!")

print("\n--- VALIDAÇÃO DAS RESTRIÇÕES BÁSICAS ---")

test_solutions = [
    (
        "Cenário original",
        ration_config,
        final_result,
    ),
    (
        "Cenário iterativo",
        iterative_config,
        iterative_final_result,
    ),
]

for name, config, result in test_solutions:

    print(f"\n--- {name} ---")

    feasible, margins = (
        optimizer._validate_basic_constraints(
            config,
            result["quantities"],
        )
    )

    print("Viável:", feasible)

    for constraint_name, margin in margins.items():

        print(
            f"{constraint_name:20}: "
            f"{margin:.10f}"
        )

    assert len(margins) == 8

    assert feasible

print("\nRestrições básicas aprovadas!")

print("\n--- TESTE DE DEFICIÊNCIA DE CÁLCIO ---")

invalid_quantities = final_result["quantities"].copy()

# Retira a suplementação de cálcio.
invalid_quantities[230] = 0.0

feasible, margins = (
    optimizer._validate_basic_constraints(
        ration_config,
        invalid_quantities,
    )
)

print("Viável:", feasible)

for name, margin in margins.items():
    print(f"{name}: {margin:.10f}")

assert not feasible

assert margins["calcium_lower"] < -tolerance

print("Teste de deficiência de cálcio aprovado!")

print("\n--- VALIDAÇÃO NUTRICIONAL COMPLETA ---")

for name, config, result in test_solutions:

    print(f"\n--- {name} ---")

    feasible, margins = optimizer._validate_solution(
        config,
        result["quantities"],
    )

    print("Viável:", feasible)

    print(
        "Quantidade de verificações:",
        len(margins),
    )

    for constraint_name, margin in margins.items():

        print(
            f"{constraint_name:20}: "
            f"{margin:.10f}"
        )

    # 14 restrições nutricionais e dois
    # limites para cada ingrediente.
    expected_margins = (
        14 + 2 * len(config.feeds_used)
    )

    assert len(margins) == expected_margins

    assert feasible

print("\nValidação nutricional completa aprovada!")

print("\n--- VALIDAÇÃO COMPLETA DA SENSIBILIDADE ---")

approved_count = 0
rejected_count = 0

for item in sensitivity_results:

    result = item["result"]

    # Ignora os casos que não produziram
    # uma solução nutricionalmente aprovada.
    if result["status"] != "NutrientFeasible":
        continue

    feasible, margins = optimizer._validate_solution(
        item["config"],
        result["quantities"],
    )

    if feasible:

        approved_count += 1

    else:

        rejected_count += 1

        print("\n--- CANDIDATO REPROVADO ---")

        print("Energia:", item["total_energy"])
        print("Proteína:", item["minimum_protein"])
        print("Caso:", result["energy_case"])
        print("Regime:", result["protein_case"])

        print("Folgas:", margins)

print("\nDietas aprovadas:", approved_count)
print("Dietas reprovadas:", rejected_count)

assert approved_count + rejected_count == 51

assert rejected_count == 0

print("\nValidação da sensibilidade aprovada!")

print("\n--- TESTE DE ARREDONDAMENTO NRC ---")

for name, config, result in test_solutions:

    print(f"\n--- {name} ---")

    # Recupera a dieta original.
    original_quantities = result["quantities"]

    # Arredonda para seis casas decimais.
    rounded_quantities = optimizer._round_quantities(
        original_quantities,
        decimals=6,
    )

    # Recalcula o custo.
    original_cost = optimizer._calculate_ration_cost(
        config,
        original_quantities,
    )

    rounded_cost = optimizer._calculate_ration_cost(
        config,
        rounded_quantities,
    )

    # Valida a dieta antes do arredondamento.
    original_feasible, original_margins = (
        optimizer._validate_solution(
            config,
            original_quantities,
        )
    )

    # Valida novamente após o arredondamento.
    rounded_feasible, rounded_margins = (
        optimizer._validate_solution(
            config,
            rounded_quantities,
        )
    )

    print("Dieta original:", original_quantities)
    print("Dieta arredondada:", rounded_quantities)

    print("Custo original:", original_cost)
    print("Custo arredondado:", rounded_cost)

    print(
        "Diferença de custo:",
        rounded_cost - original_cost,
    )

    print("Viável antes:", original_feasible)
    print("Viável depois:", rounded_feasible)

    print("\nFolgas antes e depois:")

    for constraint_name in original_margins:

        original_margin = original_margins[
            constraint_name
        ]

        rounded_margin = rounded_margins[
            constraint_name
        ]

        difference = (
            rounded_margin - original_margin
        )

        print(
            f"{constraint_name:20} | "
            f"Antes: {original_margin:14.10f} | "
            f"Depois: {rounded_margin:14.10f} | "
            f"Diferença: {difference:14.10f}"
        )

    # Confirma que a dieta original é válida.
    assert original_feasible

    # Confirma a equivalência da função objetivo.
    assert abs(
        original_cost - result["cost"]
    ) <= tolerance

    # Identifica restrições violadas pelo
    # arredondamento.
    violated_constraints = {
        constraint_name: margin
        for constraint_name, margin
        in rounded_margins.items()
        if (
            not np.isfinite(margin)
            or margin < -tolerance
        )
    }

    print(
        "\nRestrições violadas após arredondamento:",
        violated_constraints,
    )

print("\nDiagnóstico de arredondamento concluído!")

print("\n--- ARREDONDAMENTO DA SENSIBILIDADE ---")

rounding_approved = 0
rounding_rejected = 0

violation_counts = {}

for item in sensitivity_results:

    result = item["result"]

    if result["status"] != "NutrientFeasible":
        continue

    config = item["config"]

    rounded_quantities = optimizer._round_quantities(
        result["quantities"],
    )

    feasible, margins = optimizer._validate_solution(
        config,
        rounded_quantities,
    )

    if feasible:

        rounding_approved += 1

    else:

        rounding_rejected += 1

        violated_constraints = {
            name: margin
            for name, margin in margins.items()
            if (
                not np.isfinite(margin)
                or margin < -tolerance
            )
        }

        # Registra a frequência de cada violação.
        for constraint_name in violated_constraints:

            violation_counts[constraint_name] = (
                violation_counts.get(
                    constraint_name,
                    0,
                ) + 1
            )

        print(
            f"\nEnergia: {item['total_energy']} | "
            f"Proteína: {item['minimum_protein']} | "
            f"Caso: {result['energy_case']} | "
            f"Regime: {result['protein_case']}"
        )

        print("Violações:", violated_constraints)

print("\n--- RESUMO DO ARREDONDAMENTO ---")

print("Dietas aprovadas:", rounding_approved)
print("Dietas reprovadas:", rounding_rejected)

print("\nFrequência de violações:")

for name, count in violation_counts.items():

    print(f"{name:20}: {count}")

assert (
    rounding_approved + rounding_rejected
    == len(approved_results)
)

print("\nEstudo de arredondamento concluído!")

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationOptimizer,
)

from RUFAS.biophysical.animal.data_types.animal_combination import (
    AnimalCombination,
)

from RUFAS.data_structures.feed_storage_to_animal_connection import (
    NutrientStandard,
)

from unittest.mock import patch


print("\n--- TESTE DE INTEGRAÇÃO COM O RUFAS ---")

# Inicializa o RationOptimizer original,
# selecionando nosso backend linear.
integrated_optimizer = RationOptimizer(
    optimizer_backend="highs",
)

# Cria cópias dos ingredientes com os atributos
# esperados pelo RationConfig original.
integration_feeds = []

for i, feed in enumerate(ration_config.feeds_used):

    integration_feed = SimpleNamespace(
        **vars(feed)
    )

    integration_feed.purchase_cost = (
        ration_config.price_list[i]
    )

    integration_feed.lower_limit = (
        ration_config.feed_minimum_list[i]
    )

    integration_feed.limit = (
        ration_config.feed_maximum_list[i]
    )

    integration_feeds.append(integration_feed)


# Mantém a mesma tolerância de DMI utilizada
# no cenário experimental anterior.
with patch(
    "RUFAS.biophysical.animal.ration.ration_optimizer."
    "RationManager.effective_dmi_constraint_fraction",
    return_value=ration_config.dmi_constraint_fraction,
):

    # Impede que o teste execute o SLSQP
    # inadvertidamente.
    with patch(
        "RUFAS.biophysical.animal.ration.ration_optimizer.minimize",
        side_effect=AssertionError(
            "O SLSQP não deveria ser executado."
        ),
    ):

        solution, integrated_config = (
            integrated_optimizer.attempt_optimization(
                nutrient_standard=NutrientStandard.NRC,
                pen_average_body_weight=(
                    ration_config.pen_average_body_weight
                ),
                pen_average_enteric_methane=None,
                pen_average_urine_nitrogen=None,
                requirements=(
                    ration_config.animal_requirements
                ),
                initial_dry_matter_requirement=(
                    ration_config.initial_dry_matter_requirement
                ),
                initial_protein_requirement=(
                    ration_config.initial_protein_requirement
                ),
                pen_available_feeds=integration_feeds,
                animal_combination=AnimalCombination.LAC_COW,
            )
        )


print("Tipo do resultado:", type(solution).__name__)
print("Backend:", solution.optimizer_backend)
print("Sucesso:", solution.success)
print("Status:", solution.status)
print("Mensagem:", solution.message)
print("Vetor de decisão:", solution.x)
print("Custo:", solution.fun)
print("Iterações:", solution.nit)
print("Total de LPs:", solution.total_lp_solves)

# Confirma que nosso backend foi utilizado.
assert solution.optimizer_backend == "highs"

# Confirma que a otimização foi bem-sucedida.
assert solution.success

# Confirma a compatibilidade do vetor.
assert len(solution.x) == len(integration_feeds)

# Compara o custo com o experimento isolado.
assert abs(
    solution.fun - final_result["cost"]
) <= 1e-6

# Reconstrói a dieta sem arredondamento.
integrated_quantities = {
    feed.rufas_id: float(solution.x[i])
    for i, feed in enumerate(
        integrated_config.feeds_used
    )
}

# Valida utilizando nosso método completo.
feasible, margins = optimizer._validate_solution(
    integrated_config,
    integrated_quantities,
)

assert feasible

print("\nViabilidade nutricional:", feasible)
print("Quantidade de verificações:", len(margins))

print("\nIntegração com o RationOptimizer aprovada!")

from copy import deepcopy

from RUFAS.biophysical.animal.data_types.animal_combination import (
    AnimalCombination,
)

print("\n--- TESTE DAS DEMAIS CATEGORIAS NRC ---")

categories = (
    AnimalCombination.GROWING,
    AnimalCombination.CLOSE_UP,
    AnimalCombination.GROWING_AND_CLOSE_UP,
)

for category in categories:

    print(f"\n--- CATEGORIA: {category.name} ---")

    # Copia a configuração para preservar o cenário original.
    category_config = deepcopy(ration_config)

    category_config.animal_combination = category

    # Cenário nutricional sintético para teste.
    category_config.pen_average_body_weight = 400.0

    category_config.initial_dry_matter_requirement = 12.0
    category_config.initial_protein_requirement = 1000.0

    requirements = category_config.animal_requirements

    requirements.dry_matter = 12.0
    requirements.metabolizable_protein = 900.0

    requirements.maintenance_energy = 7.0
    requirements.activity_energy = 0.5
    requirements.growth_energy = 3.0
    requirements.lactation_energy = 0.0
    requirements.pregnancy_energy = 0.0

    requirements.calcium = 25.0
    requirements.phosphorus = 20.0
    requirements.process_based_phosphorus = 20.0

    # Executa a otimização linear NRC.
    result = optimizer.optimize_nrc(
        ration_config=category_config,
        max_iterations=20,
    )

    print("Status:", result["status"])
    print("Custo:", result["cost"])
    print("Dieta:", result["quantities"])
    print("Casos avaliados:", len(result["cases"]))
    print("Total de iterações:", result["total_iterations"])
    print("Total de LPs:", result["total_lp_solves"])

    # Verifica a estrutura do algoritmo.
    assert len(result["cases"]) == 2
    assert result["status"] == "NutrientFeasible"
    assert result["energy_case"] == "not_applicable"

    # Validação nutricional completa.
    feasible, margins = optimizer._validate_solution(
        ration_config=category_config,
        quantities=result["quantities"],
    )

    print("\nFolgas nutricionais:")

    for name, margin in margins.items():
        print(f"{name:25s}: {margin:.10f}")

    print("\nViabilidade nutricional:", feasible)
    print("Quantidade de verificações:", len(margins))

    assert feasible

    # Verifica as restrições energéticas aplicáveis.
    assert "maintenance" in margins
    assert "growth" in margins

    assert "lactation" not in margins
    assert "total" not in margins

    # 12 restrições nutricionais + 2 limites por ingrediente.
    expected_checks = (
        12 + 2 * len(category_config.feeds_used)
    )

    assert len(margins) == expected_checks

    print(f"Categoria {category.name} aprovada!")

print("\nTestes das categorias NRC concluídos!")

print("\n--- COMPARAÇÃO COM AS RESTRIÇÕES ORIGINAIS ---")

original_optimizer = RationOptimizer(
    optimizer_backend="slsqp"
)

for category in categories:

    config = deepcopy(category_config)

    config.animal_combination = category
    config.nutrient_standard = NutrientStandard.NRC

    result = optimizer.optimize_nrc(config)

    assert result["status"] == "NutrientFeasible"

    # Converte a dieta para o vetor utilizado pelo RuFaS.
    decision_vector = np.array([
        result["quantities"][feed.rufas_id]
        for feed in config.feeds_used
    ], dtype=float)

    # Recupera as restrições selecionadas pelo RuFaS.
    original_optimizer.set_constraints(config)

    original_constraints = (
        original_optimizer._select_constraints(category)
    )

    print(f"\nCategoria: {category.name}")
    print("Restrições originais:", len(original_constraints))

    assert len(original_constraints) == 12

    # Avalia diretamente cada restrição original.
    for constraint in original_constraints:

        function = constraint["fun"]

        margin = function(
            decision_vector,
            config,
        )

        print(f"{function.__name__:45s}: {margin:.10f}")

        assert np.isfinite(margin)
        assert margin >= -1e-6

    print("Restrições originais atendidas!")

print("\nComparação das restrições concluída!")

print("\n--- INTEGRAÇÃO DAS DEMAIS CATEGORIAS ---")

from unittest.mock import patch

from RUFAS.biophysical.animal.ration.ration_manager import (
    RationManager,
)

highs_optimizer = RationOptimizer(
    optimizer_backend="highs"
)

for category in categories:

    print(f"\nCategoria: {category.name}")

    config = deepcopy(category_config)
    config.animal_combination = category

    # Impede que o SLSQP seja utilizado durante o teste.
    with patch(
        "RUFAS.biophysical.animal.ration.ration_optimizer.minimize",
        side_effect=AssertionError(
            "O SLSQP não deveria ser utilizado!"
        ),
    ), patch.object(
        RationManager,
        "effective_dmi_constraint_fraction",
        return_value=0.30,
    ):

        result, returned_config = (
            highs_optimizer.attempt_optimization(
                nutrient_standard=NutrientStandard.NRC,
                pen_average_body_weight=config.pen_average_body_weight,
                pen_average_enteric_methane=None,
                pen_average_urine_nitrogen=None,
                requirements=config.animal_requirements,
                initial_dry_matter_requirement=(
                    config.initial_dry_matter_requirement
                ),
                initial_protein_requirement=(
                    config.initial_protein_requirement
                ),
                pen_available_feeds=integration_feeds,
                animal_combination=category,
            )
        )

    print("Backend:", result.optimizer_backend)
    print("Sucesso:", result.success)
    print("Mensagem:", result.message)
    print("Custo:", result.fun)
    print("Total de LPs:", result.total_lp_solves)
    print("Vetor de decisão:", result.x)

    assert result.optimizer_backend == "highs"
    assert result.success
    assert result.message == "NutrientFeasible"

    # Confirma a quantidade de casos avaliados.
    assert len(result.linear_result["cases"]) == 2

    # Valida novamente a dieta retornada pelo adaptador.
    quantities = {
        feed.rufas_id: float(result.x[i])
        for i, feed in enumerate(returned_config.feeds_used)
    }

    feasible, margins = optimizer._validate_solution(
        ration_config=returned_config,
        quantities=quantities,
    )

    assert feasible
    assert len(margins) == (
        12 + 2 * len(returned_config.feeds_used)
    )

    print("Viabilidade nutricional:", feasible)
    print(f"Integração de {category.name} aprovada!")

print("\nIntegração das categorias NRC concluída!")

print("\n--- TESTE DE PRESERVAÇÃO DA PRECISÃO ---")

ration = highs_optimizer.make_ration_from_solution(
    pen_available_feeds=returned_config.feeds_used,
    solution=result,
)

for i, feed in enumerate(returned_config.feeds_used):

    original_quantity = float(result.x[i])
    stored_quantity = ration[feed.rufas_id]

    print(f"\nIngrediente: {feed.rufas_id}")
    print(f"Original:   {original_quantity:.16f}")
    print(f"Armazenado: {stored_quantity:.16f}")

    # A quantidade armazenada deve ser exatamente
    # igual à quantidade retornada pelo solver.
    assert stored_quantity == original_quantity

feasible, margins = optimizer._validate_solution(
    ration_config=returned_config,
    quantities=ration,
)

assert feasible

print("\nPrecisão numérica preservada!")
print("Viabilidade nutricional:", feasible)

from RUFAS.biophysical.animal.ration.linear.diagnostics import (
    select_diagnostic_candidate,
)

print("\n--- TESTE DE DIAGNÓSTICO ---")

failed_result = {
    "status": "NoValidatedSolution",
    "cases": [
        {
            "history": [
                {
                    "quantities": {50: 10.0},
                    "cost": 12.50,
                    "margins": {
                        "maintenance": -1.0,
                        "protein_lower": -20.0,
                    },
                    "feasible": False,
                },
                {
                    "quantities": {50: 11.0},
                    "cost": 14.80,
                    "margins": {
                        "maintenance": 1.0,
                        "protein_lower": -5.0,
                    },
                    "feasible": False,
                },
            ],
        },
    ],
}

candidate = select_diagnostic_candidate(failed_result)

assert candidate is not None
assert candidate["cost"] == 14.80
assert candidate["quantities"] == {50: 11.0}

print("Candidato selecionado:", candidate["quantities"])
print("Custo:", candidate["cost"])
print("Folgas:", candidate["margins"])

# Testa uma situação sem candidatos disponíveis.
empty_result = {
    "status": "ReferenceFailed",
    "cases": [],
}

assert select_diagnostic_candidate(empty_result) is None

print("\nDiagnóstico aprovado!")

print("\n--- TESTE DE INTEGRAÇÃO DO DIAGNÓSTICO ---")

# Recupera os limites dos ingredientes.
bounds = list(zip(
    returned_config.feed_minimum_list,
    returned_config.feed_maximum_list,
))

initial_vector = result.x.copy()

# 1. Solução nutricionalmente aprovada.
approved = highs_optimizer._attempt_linear_optimization(
    ration_config=returned_config,
    bounds=bounds,
    initial_decision_vector=initial_vector,
)

assert approved.success
assert approved.solution_source == "validated_solution"

print("Solução aprovada: OK")


# 2. Solução encontrada, mas reprovada.
diagnostic_quantities = {
    feed.rufas_id: float(initial_vector[i])
    for i, feed in enumerate(returned_config.feeds_used)
}

diagnostic_result = {
    "status": "NoValidatedSolution",
    "quantities": {},
    "cost": None,
    "total_iterations": 1,
    "total_lp_solves": 2,
    "cases": [
        {
            "history": [
                {
                    "quantities": diagnostic_quantities,
                    "cost": 10.0,
                    "margins": {"protein_lower": -5.0},
                    "feasible": False,
                },
            ],
        },
    ],
}

with patch.object(
    LinearRationOptimizer,
    "optimize_nrc",
    return_value=diagnostic_result,
):

    rejected = highs_optimizer._attempt_linear_optimization(
        ration_config=returned_config,
        bounds=bounds,
        initial_decision_vector=initial_vector,
    )

assert not rejected.success
assert rejected.solution_source == "diagnostic_candidate"

print("Candidato para diagnóstico: OK")


# 3. Nenhuma solução encontrada.
no_candidate_result = {
    "status": "ReferenceFailed",
    "quantities": {},
    "cost": None,
    "cases": [],
    "total_iterations": 0,
    "total_lp_solves": 1,
}

with patch.object(
    LinearRationOptimizer,
    "optimize_nrc",
    return_value=no_candidate_result,
):

    failed = highs_optimizer._attempt_linear_optimization(
        ration_config=returned_config,
        bounds=bounds,
        initial_decision_vector=initial_vector,
    )

assert not failed.success
assert failed.solution_source == "no_candidate"
assert failed.fun is None

print("Ausência de candidato: OK")

print("\nIntegração do diagnóstico aprovada!")

print("\n--- TESTE DA INSTRUMENTAÇÃO COMPUTACIONAL ---")

# Recupera as métricas registradas pelo RationOptimizer.
backend = result["backend_used"]
solver_time = result["solver_time"]
optimization_time = result["optimization_time"]
preparation_time = result["preparation_time"]

print(f"Backend utilizado: {backend}")

print(f"Tempo de preparação: {preparation_time:.8f} s")
print(f"Tempo do método: {solver_time:.8f} s")
print(f"Tempo total: {optimization_time:.8f} s")

# Verifica o backend efetivamente utilizado.
assert backend == "highs"

# Verifica se os tempos são válidos.
assert preparation_time >= 0
assert solver_time > 0
assert optimization_time >= solver_time

# Verifica a consistência dos tempos registrados.
assert abs(
    optimization_time
    - (preparation_time + solver_time)
) < 1e-9

print("\nInstrumentação computacional aprovada!")