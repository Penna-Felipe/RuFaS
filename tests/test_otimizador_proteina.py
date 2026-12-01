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

from RUFAS.biophysical.animal.animal_module_constants import (
    AnimalModuleConstants,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    FeedInRation,
    NutritionSupplyCalculator,
)

# Localiza a pasta raiz do projeto.
project_root = Path(__file__).resolve().parents[1]

# Localiza a biblioteca nutricional NRC.
feed_path = (
    project_root
    / "input"
    / "data"
    / "feed"
    / "NRC_comp.csv"
)

# IDs dos ingredientes utilizados no experimento.
selected_ids = [18, 44, 50, 167]

# Armazena os registros encontrados no CSV.
feed_records = {}

# Abre a biblioteca nutricional NRC.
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

# Verifica se todos os ingredientes foram encontrados.
assert set(feed_records) == set(selected_ids)

feeds = []

for feed_id in selected_ids:

    row = feed_records[feed_id]

    feed = SimpleNamespace(

        # Identificação.
        rufas_id=feed_id,

        # Categoria nutricional.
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

        # Taxa de degradação ruminal.
        Kd=float(row["Kd"]),

        # Digestibilidade intestinal da RUP.
        dRUP=float(row["dRUP"]),

        # Minerais.
        calcium=float(row["calcium"]),
        phosphorus=float(row["phosphorus"]),

        # Classificações booleanas.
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

reference_quantities = {
    18: 3.0,
    44: 6.0,
    50: 8.0,
    167: 3.0,
}

ration_config = SimpleNamespace(

    feeds_used=feeds,

    # Peso corporal médio da baia.
    pen_average_body_weight=600.0,

    # Exigência inicial de proteína metabolizável.
    initial_protein_requirement=2000.0,

    # Exigências nutricionais atuais.
    animal_requirements=SimpleNamespace(
        metabolizable_protein=1800.0,
    ),
)

optimizer = LinearRationOptimizer()

(
    microbial_tdn_coefficients,
    microbial_rdp_coefficients,
    digestible_rup_coefficients,
    endogenous_coefficients,
) = optimizer._calculate_protein_coefficients(
    ration_config,
    reference_quantities,
)

print("\n--- COEFICIENTES PROTEICOS NRC ---")

for i, feed in enumerate(feeds):

    print(f"\nIngrediente: {feed.rufas_id}")

    print(f"Proteína bruta: {feed.CP}%")

    print(
        "Potencial microbiano TDN:",
        microbial_tdn_coefficients[i],
    )

    print(
        "Potencial microbiano RDP:",
        microbial_rdp_coefficients[i],
    )

    print(
        "RUP digestível:",
        digestible_rup_coefficients[i],
    )

    print(
        "Proteína endógena:",
        endogenous_coefficients[i],
    )

reference_vector = np.array([
    reference_quantities[feed.rufas_id]
    for feed in feeds
], dtype=float)

# Potencial de produção microbiana pelo TDN.
microbial_tdn = np.dot(
    microbial_tdn_coefficients,
    reference_vector,
)

# Potencial de produção microbiana pela RDP.
microbial_rdp = np.dot(
    microbial_rdp_coefficients,
    reference_vector,
)

# Proteína não degradável digestível.
digestible_rup = np.dot(
    digestible_rup_coefficients,
    reference_vector,
)

# Proteína metabolizável endógena.
endogenous_protein = np.dot(
    endogenous_coefficients,
    reference_vector,
)

# Produção efetiva de proteína microbiana.
microbial_protein = 0.64 * min(
    microbial_tdn,
    microbial_rdp,
)

# Oferta total pelos coeficientes fixos.
linear_mp = (
    microbial_protein
    + digestible_rup
    + endogenous_protein
)

# Calcula a oferta de proteína metabolizável
# utilizando as equações originais do RuFaS.
original_mp, protein_requirement = (
    RationOptimizer
    ._calculate_protein_constraint_parameters(
        reference_vector,
        ration_config,
        use_initial_requirement=False,
    )
)

print("\n--- VALIDAÇÃO PROTEICA ---")

print(
    "Potencial microbiano TDN:",
    microbial_tdn,
)

print(
    "Potencial microbiano RDP:",
    microbial_rdp,
)

if microbial_tdn <= microbial_rdp:
    print("Regime limitante: TDN")
else:
    print("Regime limitante: RDP")

print("Proteína microbiana:", microbial_protein)
print("RUP digestível:", digestible_rup)
print("Proteína endógena:", endogenous_protein)

print("\nProteína original:", original_mp)
print("Proteína pelos coeficientes:", linear_mp)

error = abs(original_mp - linear_mp)

print("Erro absoluto:", error)

tolerance = 1e-6

assert np.isfinite(original_mp)
assert np.isfinite(linear_mp)

assert error <= tolerance

print("Validação dos coeficientes proteicos aprovada!")

print("\n--- RESTRIÇÕES PROTEICAS ORIGINAIS ---")

lower_margin = (
    RationOptimizer.protein_constraint_lower(
        reference_vector,
        ration_config,
    )
)

upper_margin = (
    RationOptimizer.protein_constraint_upper(
        reference_vector,
        ration_config,
    )
)

print("Folga inferior:", lower_margin)
print("Folga superior:", upper_margin)

# Exigência mínima de proteína metabolizável.
minimum_protein = (
    ration_config.animal_requirements.metabolizable_protein
)

# Limite máximo de proteína metabolizável.
maximum_protein = (
    ration_config.initial_protein_requirement
    * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR
)

# Folgas esperadas de acordo com nossa modelagem.
expected_lower_margin = linear_mp - minimum_protein

expected_upper_margin = maximum_protein - linear_mp

assert abs(
    lower_margin - expected_lower_margin
) <= tolerance

assert abs(
    upper_margin - expected_upper_margin
) <= tolerance

print("Equações das restrições proteicas aprovadas!")

print("\n--- TESTE DOS REGIMES PROTEICOS ---")

# Reúne os coeficientes calculados anteriormente.
protein_coefficients = (
    microbial_tdn_coefficients,
    microbial_rdp_coefficients,
    digestible_rup_coefficients,
    endogenous_coefficients,
)

# Preços artificiais para o experimento.
prices = [
    0.8,  # Feno
    1.0,  # Milho
    0.6,  # Forragem de milho
    2.6,  # Farelo de soja
]

# Limites artificiais de fornecimento.
minimum_quantities = [0.0, 0.0, 5.0, 0.0]
maximum_quantities = [10.0, 10.0, 15.0, 8.0]

protein_cases = ["tdn", "rdp"]

protein_results = []

for protein_case in protein_cases:

    print(f"\n--- REGIME: {protein_case.upper()} ---")

    # Cria um problema linear independente.
    model = pulp.LpProblem(
        f"Protein_Test_{protein_case}",
        pulp.LpMinimize,
    )

    # Cria as variáveis de decisão.
    variables = [
        pulp.LpVariable(
            name=f"feed_{feed.rufas_id}",
            lowBound=minimum_quantities[i],
            upBound=maximum_quantities[i],
            cat=pulp.LpContinuous,
        )
        for i, feed in enumerate(feeds)
    ]

    # Função objetivo: minimizar o custo.
    model += pulp.lpSum(
        prices[i] * variables[i]
        for i in range(len(variables))
    ), "Total_Feed_Cost"

    # Fixa o consumo de matéria seca em 20 kg.
    model += (
        pulp.lpSum(variables) == 20.0,
        "Fixed_Dry_Matter",
    )

    # Adiciona as restrições de proteína.
    optimizer._add_protein_constraints(
        model,
        variables,
        ration_config,
        protein_coefficients,
        protein_case,
    )

    # Resolve utilizando o HiGHS.
    status = model.solve(optimizer.solver)

    print("Status:", pulp.LpStatus[status])

    if status != pulp.LpStatusOptimal:
        continue

    # Recupera as quantidades encontradas.
    solution_vector = np.array([
        variable.varValue
        for variable in variables
    ], dtype=float)

    quantities = {
        feed.rufas_id: solution_vector[i]
        for i, feed in enumerate(feeds)
    }

    cost = pulp.value(model.objective)

    print("Quantidades:", quantities)
    print("Matéria seca:", sum(solution_vector))
    print("Custo:", cost)

        # Calcula os componentes proteicos utilizando
    # os coeficientes congelados.
    linear_tdn = np.dot(
        microbial_tdn_coefficients,
        solution_vector,
    )

    linear_rdp = np.dot(
        microbial_rdp_coefficients,
        solution_vector,
    )

    linear_rup = np.dot(
        digestible_rup_coefficients,
        solution_vector,
    )

    linear_endogenous = np.dot(
        endogenous_coefficients,
        solution_vector,
    )

    # Calcula a oferta proteica aproximada.
    linear_supply = (
        0.64 * min(linear_tdn, linear_rdp)
        + linear_rup
        + linear_endogenous
    )

    # Recupera as exigências proteicas.
    minimum_protein = (
        ration_config.animal_requirements
        .metabolizable_protein
    )

    maximum_protein = (
        ration_config.initial_protein_requirement
        * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR
    )

    # Valida os limites do modelo linear.
    assert linear_supply >= minimum_protein - tolerance

    assert linear_supply <= maximum_protein + tolerance

    # Valida a condição matemática do regime.
    if protein_case == "tdn":

        assert linear_tdn <= linear_rdp + tolerance

    else:

        assert linear_rdp <= linear_tdn + tolerance

    print("Potencial TDN:", linear_tdn)
    print("Potencial RDP:", linear_rdp)
    print("Proteína linear:", linear_supply)

    print("Validação do modelo linear aprovada!")

        # Recalcula a proteína utilizando a própria
    # dieta encontrada pelo solver.
    original_supply, _ = (
        RationOptimizer
        ._calculate_protein_constraint_parameters(
            solution_vector,
            ration_config,
            use_initial_requirement=False,
        )
    )

    # Calcula as folgas pelas restrições originais.
    original_lower_margin = (
        RationOptimizer.protein_constraint_lower(
            solution_vector,
            ration_config,
        )
    )

    original_upper_margin = (
        RationOptimizer.protein_constraint_upper(
            solution_vector,
            ration_config,
        )
    )

    # Diferença entre a aproximação e o modelo original.
    approximation_error = (
        linear_supply - original_supply
    )

    # Verifica a viabilidade proteica original.
    protein_feasible = all(
        np.isfinite(margin)
        and margin >= -tolerance
        for margin in (
            original_lower_margin,
            original_upper_margin,
        )
    )

    print("\n--- VALIDAÇÃO ORIGINAL ---")

    print("Proteína linear:", linear_supply)
    print("Proteína original:", original_supply)
    print("Erro da aproximação:", approximation_error)

    print("Folga inferior:", original_lower_margin)
    print("Folga superior:", original_upper_margin)

    print("Proteicamente viável:", protein_feasible)

    # Armazena o resultado para comparação posterior.
    protein_results.append({
        "case": protein_case,
        "cost": cost,
        "quantities": quantities,
        "linear_supply": linear_supply,
        "original_supply": original_supply,
        "approximation_error": approximation_error,
        "feasible": protein_feasible,
    })
print("\n--- COMPARAÇÃO DOS REGIMES PROTEICOS ---")

# Confirma que pelo menos um LP foi resolvido.
assert protein_results

for item in protein_results:

    print(
        f"Regime: {item['case']} | "
        f"Custo: {item['cost']:.6f} | "
        f"MP linear: {item['linear_supply']:.6f} | "
        f"MP original: {item['original_supply']:.6f} | "
        f"Viável: {item['feasible']}"
    )

# Seleciona somente soluções proteicamente aprovadas.
feasible_results = [
    item
    for item in protein_results
    if item["feasible"]
]

if feasible_results:

    best_result = min(
        feasible_results,
        key=lambda item: item["cost"],
    )

    print("\nMelhor solução proteicamente viável:")
    print("Regime:", best_result["case"])
    print("Custo:", best_result["cost"])
    print("Dieta:", best_result["quantities"])

else:

    print(
        "\nNenhuma solução passou "
        "na validação proteica original."
    )

print("\nTeste dos regimes proteicos concluído!")

print("\n--- TESTE DO MÉTODO DE VALIDAÇÃO PROTEICA ---")

for item in protein_results:

    feasible, margins = (
        optimizer._validate_protein_constraints(
            ration_config,
            item["quantities"],
            tolerance,
        )
    )

    print("\nRegime:", item["case"])
    print("Viável:", feasible)
    print("Folgas:", margins)

    # Verifica se o novo método reproduz
    # o resultado da validação anterior.
    assert feasible == item["feasible"]

    # Recupera a oferta original armazenada.
    original_supply = item["original_supply"]

    # Recupera as exigências proteicas.
    minimum_protein = (
        ration_config.animal_requirements
        .metabolizable_protein
    )

    maximum_protein = (
        ration_config.initial_protein_requirement
        * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR
    )

    # Verifica a folga inferior.
    assert abs(
        margins["protein_lower"]
        - (original_supply - minimum_protein)
    ) <= tolerance

    # Verifica a folga superior.
    assert abs(
        margins["protein_upper"]
        - (maximum_protein - original_supply)
    ) <= tolerance

print("\nMétodo de validação proteica aprovado!")

print("\n--- TESTE DE DEFICIÊNCIA PROTEICA ---")

# Dieta experimental sem farelo de soja.
low_protein_quantities = {
    18: 5.0,
    44: 5.0,
    50: 10.0,
    167: 0.0,
}

feasible, margins = (
    optimizer._validate_protein_constraints(
        ration_config,
        low_protein_quantities,
        tolerance,
    )
)

print("Dieta:", low_protein_quantities)
print("Viável:", feasible)
print("Folgas:", margins)

# Esperamos que a dieta apresente
# deficiência de proteína metabolizável.
assert not feasible
assert margins["protein_lower"] < -tolerance

print("Teste de deficiência proteica aprovado!")

print("\n--- TESTE DE EXCESSO PROTEICO ---")

# Dieta experimental com grande quantidade
# de farelo de soja.
high_protein_quantities = {
    18: 2.0,
    44: 0.0,
    50: 10.0,
    167: 8.0,
}

feasible, margins = (
    optimizer._validate_protein_constraints(
        ration_config,
        high_protein_quantities,
        tolerance,
    )
)

print("Dieta:", high_protein_quantities)
print("Viável:", feasible)
print("Folgas:", margins)

# Esperamos que a dieta ultrapasse
# o limite máximo de proteína metabolizável.
assert not feasible
assert margins["protein_upper"] < -tolerance

print("Teste de excesso proteico aprovado!")

print("\n--- PREPARAÇÃO DO MODELO NRC COMPLETO ---")

# Cria uma configuração independente para
# não alterar os testes proteicos anteriores.
complete_config = SimpleNamespace(
    feeds_used=feeds,

    # Preços por kg de matéria seca.
    price_list=[0.8, 1.0, 0.6, 2.6],

    # Limites individuais dos ingredientes.
    feed_minimum_list=[0.0, 0.0, 5.0, 0.0],
    feed_maximum_list=[10.0, 10.0, 15.0, 8.0],

    # Composição nutricional dos ingredientes.
    NDF_list=[feed.NDF for feed in feeds],
    EE_list=[feed.EE for feed in feeds],
    TDN_list=[feed.TDN for feed in feeds],

    # Parâmetros iniciais.
    initial_dry_matter_requirement=20.0,
    initial_protein_requirement=2000.0,

    # Tolerância relativa de matéria seca.
    dmi_constraint_fraction=0.30,

    # Peso corporal médio da baia.
    pen_average_body_weight=600.0,

    # Exigências nutricionais atuais.
    animal_requirements=SimpleNamespace(

        # Matéria seca em kg/dia.
        dry_matter=20.0,

        # Proteína metabolizável em g/dia.
        metabolizable_protein=1800.0,

        # Minerais em g/dia.
        calcium=35.0,
        phosphorus=35.0,
        process_based_phosphorus=35.0,

        # Energia em Mcal/dia.
        maintenance_energy=9.0,
        activity_energy=1.0,
        lactation_energy=15.0,
        pregnancy_energy=0.5,
        growth_energy=1.0,

        total_energy_requirement=26.5,
    ),
)

print("\n--- DIETA DE REFERÊNCIA NRC ---")

complete_reference = optimizer.optimize(
    complete_config
)

print("Status:", complete_reference["status"])
print("Dieta:", complete_reference["quantities"])
print("Custo:", complete_reference["cost"])

assert complete_reference["status"] == "Optimal"

complete_reference_quantities = (
    complete_reference["quantities"]
)

print(
    "Matéria seca:",
    sum(complete_reference_quantities.values()),
)

print("Dieta de referência gerada!")

print("\n--- TESTE DOS SEIS MODELOS NRC ---")

energy_cases = [
    "maintenance",
    "lactation",
    "growth",
]

protein_cases = [
    "tdn",
    "rdp",
]

nrc_results = []

for energy_case in energy_cases:

    for protein_case in protein_cases:

        print(
            f"\n--- CASO: "
            f"{energy_case} / {protein_case} ---"
        )

        # Constrói o problema linear completo.
        model, variables = optimizer._build_nrc_model(
            complete_config,
            complete_reference_quantities,
            energy_case,
            protein_case,
        )

        # Confirma o número de restrições.
        print(
            "Número de restrições:",
            len(model.constraints),
        )

        assert len(model.constraints) == 15

        # Resolve utilizando o HiGHS.
        status = model.solve(optimizer.solver)

        solver_status = pulp.LpStatus[status]

        print("Status:", solver_status)

        # Registra casos sem solução ótima.
        if status != pulp.LpStatusOptimal:

            nrc_results.append({
                "energy_case": energy_case,
                "protein_case": protein_case,
                "status": solver_status,
                "cost": None,
                "quantities": {},
                "feasible": False,
            })

            continue

        # Recupera a composição da dieta.
        quantities = {
            feed.rufas_id: float(variables[i].varValue)
            for i, feed in enumerate(feeds)
        }

        # Recupera o custo.
        cost = pulp.value(model.objective)

        print("Quantidades:", quantities)
        print("Matéria seca:", sum(quantities.values()))
        print("Custo:", cost)

        # Valida energia e proteína pelas
        # equações originais do RuFaS.
        feasible, margins = (
            optimizer._validate_nonlinear_constraints(
                complete_config,
                quantities,
            )
        )

        print("\nFolgas nutricionais originais:")

        for name, margin in margins.items():

            print(f"{name}: {margin:.10f}")

        print(
            "Energia e proteína atendidas:",
            feasible,
        )

        # Armazena os resultados.
        nrc_results.append({
            "energy_case": energy_case,
            "protein_case": protein_case,
            "status": solver_status,
            "quantities": quantities,
            "cost": cost,
            "margins": margins,
            "feasible": feasible,
        })

print("\n--- COMPARAÇÃO DOS SEIS CASOS NRC ---")

assert len(nrc_results) == 6

for item in nrc_results:

    cost_text = (
        f"{item['cost']:.6f}"
        if item["cost"] is not None
        else "-"
    )

    print(
        f"Energia: {item['energy_case']:12} | "
        f"Proteína: {item['protein_case']:3} | "
        f"Status: {item['status']:10} | "
        f"Custo: {cost_text:10} | "
        f"Viável: {item['feasible']}"
    )

# Seleciona somente os candidatos aprovados
# na validação de energia e proteína.
validated_results = [
    item
    for item in nrc_results
    if item["feasible"]
]

if validated_results:

    best_nrc_result = min(
        validated_results,
        key=lambda item: item["cost"],
    )

    print("\n--- MELHOR CANDIDATO NRC ---")

    print(
        "Caso energético:",
        best_nrc_result["energy_case"],
    )

    print(
        "Regime proteico:",
        best_nrc_result["protein_case"],
    )

    print("Custo:", best_nrc_result["cost"])
    print("Dieta:", best_nrc_result["quantities"])
    print("Folgas:", best_nrc_result["margins"])

else:

    print(
        "\nNenhum candidato passou na "
        "validação conjunta de energia e proteína."
    )

print("\nTeste dos seis modelos NRC concluído!")

print("\n--- DIAGNÓSTICO DA REFERÊNCIA NRC ---")

reference_feasible, reference_margins = (
    optimizer._validate_nonlinear_constraints(
        complete_config,
        complete_reference_quantities,
    )
)

print("Dieta:", complete_reference_quantities)

print(
    "Matéria seca:",
    sum(complete_reference_quantities.values()),
)

print("Custo:", complete_reference["cost"])

print("\nFolgas nutricionais originais:")

for name, margin in reference_margins.items():

    print(f"{name}: {margin:.10f}")

print(
    "Energia e proteína atendidas:",
    reference_feasible,
)

complete_reference_vector = np.array([
    complete_reference_quantities[feed.rufas_id]
    for feed in feeds
], dtype=float)

reference_mp, _ = (
    RationOptimizer
    ._calculate_protein_constraint_parameters(
        complete_reference_vector,
        complete_config,
        use_initial_requirement=False,
    )
)

print("\nProteína metabolizável:", reference_mp)

print(
    "Proteína mínima:",
    complete_config.animal_requirements.metabolizable_protein,
)

print(
    "Proteína máxima:",
    complete_config.initial_protein_requirement
    * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR,
)

print("\n--- DIAGNÓSTICO: BÁSICO + ENERGIA ---")

energy_coefficients = (
    optimizer._calculate_energy_coefficients(
        complete_config,
        complete_reference_quantities,
    )
)

for energy_case in energy_cases:

    model, variables = optimizer._build_base_model(
        complete_config
    )

    optimizer._add_energy_constraints(
        model,
        variables,
        complete_config,
        energy_coefficients,
    )

    optimizer._add_total_energy_constraint(
        model,
        variables,
        complete_config,
        energy_coefficients,
        energy_case,
    )

    status = model.solve(optimizer.solver)

    print(
        "Caso:",
        energy_case,
        "| Status:",
        pulp.LpStatus[status],
    )

    if status == pulp.LpStatusOptimal:

        print("Custo:", pulp.value(model.objective))

print("\n--- DIAGNÓSTICO: BÁSICO + PROTEÍNA ---")

complete_protein_coefficients = (
    optimizer._calculate_protein_coefficients(
        complete_config,
        complete_reference_quantities,
    )
)

for protein_case in protein_cases:

    model, variables = optimizer._build_base_model(
        complete_config
    )

    optimizer._add_protein_constraints(
        model,
        variables,
        complete_config,
        complete_protein_coefficients,
        protein_case,
    )

    status = model.solve(optimizer.solver)

    print(
        "Regime:",
        protein_case,
        "| Status:",
        pulp.LpStatus[status],
    )

    if status == pulp.LpStatusOptimal:

        print("Custo:", pulp.value(model.objective))

print("\n--- DIAGNÓSTICO DOS LIMITES PROTEICOS ---")

constraints_to_remove = [
    "Metabolizable_Protein_Minimum",
    "Metabolizable_Protein_Maximum",
]

for protein_case in protein_cases:

    for constraint_name in constraints_to_remove:

        # Reconstrói o modelo para que cada
        # experimento seja independente.
        model, variables = optimizer._build_base_model(
            complete_config
        )

        optimizer._add_protein_constraints(
            model,
            variables,
            complete_config,
            complete_protein_coefficients,
            protein_case,
        )

        # Remove somente a restrição investigada.
        del model.constraints[constraint_name]

        # Resolve o problema modificado.
        status = model.solve(optimizer.solver)

        print(
            "Regime:", protein_case,
            "| Restrição removida:", constraint_name,
            "| Status:", pulp.LpStatus[status],
        )

        if status == pulp.LpStatusOptimal:

            quantities = {
                feed.rufas_id: float(variables[i].varValue)
                for i, feed in enumerate(feeds)
            }

            print("Dieta:", quantities)
            print("Custo:", pulp.value(model.objective))

            feasible, margins = (
                optimizer._validate_protein_constraints(
                    complete_config,
                    quantities,
                )
            )

            print("Folgas originais:", margins)

print("\n--- COMPOSIÇÃO NUTRICIONAL DOS INGREDIENTES ---")

for feed in feeds:

    print(f"\nIngrediente: {feed.rufas_id}")
    print("Categoria:", feed.feed_type)
    print("Proteína bruta:", feed.CP)
    print("Cálcio:", feed.calcium)
    print("Fósforo:", feed.phosphorus)
    print("FDN:", feed.NDF)
    print("Gordura:", feed.EE)
    print("TDN:", feed.TDN)
    print("DE:", feed.DE)

print("\n--- COEFICIENTES MINERAIS POR INGREDIENTE ---")

for feed in feeds:

    # Considera exatamente 1 kg de matéria seca.
    unit_feed = FeedInRation(
        amount=1.0,
        info=feed,
    )

    calcium_supply = (
        NutritionSupplyCalculator
        .calculate_calcium_supply([unit_feed])
    )

    phosphorus_supply = (
        NutritionSupplyCalculator
        .calculate_phosphorus_supply([unit_feed])
    )

    print(f"\nIngrediente: {feed.rufas_id}")

    print(
        f"Cálcio aproveitável: "
        f"{calcium_supply:.6f} g/kg MS"
    )

    print(
        f"Fósforo aproveitável: "
        f"{phosphorus_supply:.6f} g/kg MS"
    )

    print("\n--- FOLGAS DAS RESTRIÇÕES BÁSICAS ---")

model, variables = optimizer._build_base_model(
    complete_config
)

status = model.solve(optimizer.solver)

assert status == pulp.LpStatusOptimal

for name, constraint in model.constraints.items():

    residual = float(constraint.value())

    # No PuLP:
    # sense = -1 representa <=
    # sense =  1 representa >=
    # sense =  0 representa ==

    if constraint.sense == pulp.LpConstraintLE:

        margin = -residual

    elif constraint.sense == pulp.LpConstraintGE:

        margin = residual

    else:

        margin = -abs(residual)

    active = abs(margin) <= tolerance

    print(
        f"{name:30} | "
        f"Folga: {margin:12.6f} | "
        f"Ativa: {active}"
    )

print("\n--- MENOR PROTEÍNA POSSÍVEL NO MODELO BÁSICO ---")

(
    tdn_coefficients,
    rdp_coefficients,
    rup_coefficients,
    endogenous_coefficients,
) = complete_protein_coefficients

minimum_protein_results = []

for protein_case in ("tdn", "rdp"):

    # Constrói o modelo com as oito restrições básicas.
    model, variables = optimizer._build_base_model(
        complete_config
    )

    # Expressões lineares dos componentes proteicos.
    microbial_tdn = pulp.lpSum(
        tdn_coefficients[i] * variables[i]
        for i in range(len(variables))
    )

    microbial_rdp = pulp.lpSum(
        rdp_coefficients[i] * variables[i]
        for i in range(len(variables))
    )

    digestible_rup = pulp.lpSum(
        rup_coefficients[i] * variables[i]
        for i in range(len(variables))
    )

    endogenous = pulp.lpSum(
        endogenous_coefficients[i] * variables[i]
        for i in range(len(variables))
    )

    # Identifica o regime microbiano.
    if protein_case == "tdn":

        model += microbial_tdn <= microbial_rdp

        microbial_protein = 0.64 * microbial_tdn

    else:

        model += microbial_rdp <= microbial_tdn

        microbial_protein = 0.64 * microbial_rdp

    # Oferta total de proteína metabolizável.
    protein_supply = (
        microbial_protein
        + digestible_rup
        + endogenous
    )

    # Substitui a função objetivo original.
    #
    # Agora minimizamos a proteína,
    # e não o custo da alimentação.
    model.setObjective(protein_supply)

    status = model.solve(optimizer.solver)

    print("\nRegime:", protein_case)
    print("Status:", pulp.LpStatus[status])

    if status != pulp.LpStatusOptimal:
        continue

    minimum_mp = float(
        pulp.value(protein_supply)
    )

    quantities = {
        feed.rufas_id: float(variables[i].varValue)
        for i, feed in enumerate(feeds)
    }

    print("Menor proteína linear:", minimum_mp)
    print("Dieta:", quantities)
    print("Matéria seca:", sum(quantities.values()))

    # Verifica também a oferta original.
    solution_vector = np.array([
        quantities[feed.rufas_id]
        for feed in feeds
    ], dtype=float)

    original_supply, _ = (
        RationOptimizer
        ._calculate_protein_constraint_parameters(
            solution_vector,
            complete_config,
            use_initial_requirement=False,
        )
    )

    print("Proteína original:", original_supply)

    minimum_protein_results.append({
        "case": protein_case,
        "linear_supply": minimum_mp,
        "original_supply": original_supply,
        "quantities": quantities,
    })

if minimum_protein_results:

    best_minimum = min(
        minimum_protein_results,
        key=lambda item: item["linear_supply"],
    )

    maximum_allowed = (
        complete_config.initial_protein_requirement
        * AnimalModuleConstants.PROTEIN_UPPER_LIMIT_FACTOR
    )

    print("\n--- RESULTADO DO DIAGNÓSTICO ---")

    print(
        "Menor oferta proteica linear:",
        best_minimum["linear_supply"],
    )

    print(
        "Limite máximo permitido:",
        maximum_allowed,
    )

    print(
        "Diferença:",
        best_minimum["linear_supply"] - maximum_allowed,
    )