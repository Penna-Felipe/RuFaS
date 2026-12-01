from types import SimpleNamespace
import numpy as np
import pulp

from RUFAS.biophysical.animal.ration.otimizador_alimentar_linear import (
    LinearRationOptimizer,
)

from RUFAS.biophysical.animal.ration.ration_optimizer import (
    RationOptimizer,
    RationConfig
)

from RUFAS.data_structures.feed_storage_to_animal_connection import (
    FeedComponentType,
)

from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import (
    NutritionSupplyCalculator,
)
feeds = [
    # Milho
    SimpleNamespace(
        rufas_id=18,
        NDF=12.0,
        EE=4.0,
        calcium=0.03,
        phosphorus=0.30,
        TDN=88.0,
        DE=3.80,
        is_fat=False,
        feed_type=FeedComponentType.CONC,
    ),

    # Farelo de soja
    SimpleNamespace(
        rufas_id=44,
        NDF=15.0,
        EE=2.0,
        calcium=0.30,
        phosphorus=0.65,
        TDN=84.0,
        DE=3.65,
        is_fat=False,
        feed_type=FeedComponentType.CONC,
    ),

    # Silagem
    SimpleNamespace(
        rufas_id=50,
        NDF=42.0,
        EE=3.0,
        calcium=0.35,
        phosphorus=0.25,
        TDN=68.0,
        DE=2.90,
        is_fat=False,
        feed_type=FeedComponentType.FORAGE,
    ),
]

ration_config = SimpleNamespace(
    feeds_used=feeds,

    price_list=[1.00, 2.60, 1.05],

    feed_minimum_list=[0.0, 0.0, 5.0],

    feed_maximum_list=[8.0, 5.0, 20.0],

    # Percentuais de extrato etéreo dos ingredientes.
    EE_list=[feed.EE for feed in feeds],

    # Concentrações de FDN dos ingredientes (%).
    NDF_list=[feed.NDF for feed in feeds],

    animal_requirements=SimpleNamespace(
    # Matéria seca (kg/dia).
    dry_matter=20.0,

    # Minerais (g/dia).
    calcium=7.0,
    phosphorus=20.0,
    process_based_phosphorus=25.0,

    # Energia (Mcal/dia).
    maintenance_energy=9.0,
    activity_energy=1.0,
    lactation_energy=15.0,
    pregnancy_energy=0.5,
    growth_energy=1.0,

    total_energy_requirement=26.5,
    ),

    # Exigência inicial de matéria seca.
    initial_dry_matter_requirement=22.0,

    # Tolerância utilizada neste cenário de teste.
    dmi_constraint_fraction=0.30,

    pen_average_body_weight=600.0,
)

print("\n--- DEBUG DA CONFIGURAÇÃO ---")

print("Ingredientes:", len(ration_config.feeds_used))
print("Preços:", len(ration_config.price_list))
print("Limites mínimos:", len(ration_config.feed_minimum_list))
print("Limites máximos:", len(ration_config.feed_maximum_list))
print("NDF:", len(ration_config.NDF_list))
print("EE:", len(ration_config.EE_list))

print(
    "IDs dos ingredientes:",
    [feed.rufas_id for feed in ration_config.feeds_used],
)

print("\n--- ATRIBUTOS ENERGÉTICOS ---")

for feed in ration_config.feeds_used:
    print(
        f"ID: {feed.rufas_id}",
        f"TDN: {getattr(feed, 'TDN', 'AUSENTE')}",
        f"DE: {getattr(feed, 'DE', 'AUSENTE')}",
        f"is_fat: {getattr(feed, 'is_fat', 'AUSENTE')}",
    )

# Initializes the optimizer.
optimizer = LinearRationOptimizer()

# Solves the model.
result = optimizer.optimize(ration_config)

# Displays the results.
print("Status:", result["status"])
print("Quantities:", result["quantities"])
print("Total cost:", result["cost"])
print(
    "Matéria seca total:",
    sum(result["quantities"].values()),
)

# Converte a solução do HiGHS em um vetor de decisão
# compatível com o otimizador original do RuFaS.
decision_vector = np.array([
    result["quantities"][feed.rufas_id]
    for feed in ration_config.feeds_used
], dtype=float)

# Avalia a solução utilizando as funções originais do RuFaS.
original_cost = RationOptimizer.objective(
    decision_vector,
    ration_config,
)

original_dmi_lower = RationOptimizer.DMI_constraint_lower(
    decision_vector,
    ration_config,
)

original_dmi_upper = RationOptimizer.DMI_constraint_upper(
    decision_vector,
    ration_config,
)

# Exibe os resultados da validação.
print("\n--- VALIDAÇÃO PELO MODELO ORIGINAL ---")

print("Custo original:", original_cost)
print("Restrição DMI inferior:", original_dmi_lower)
print("Restrição DMI superior:", original_dmi_upper)

# Tolerância para diferenças numéricas de ponto flutuante.
tolerance = 1e-6

# Verifica se o solver encontrou uma solução ótima.
assert result["status"] == "Optimal"

# Verifica se o custo esperado foi encontrado.
assert abs(result["cost"] - 14.303333333333333) <= tolerance

# Verifica a equivalência entre as funções objetivo.
assert abs(result["cost"] - original_cost) <= tolerance

# Verifica o atendimento das restrições originais.
assert original_dmi_lower >= -tolerance
assert original_dmi_upper >= -tolerance

print("\nValidação aprovada!")

# Cria uma configuração inviável para testar
# o tratamento de problemas sem solução.
infeasible_config = SimpleNamespace(
    **vars(ration_config)
)

# Altera as exigências sem modificar a configuração original.
infeasible_config.animal_requirements = SimpleNamespace(
    **vars(ration_config.animal_requirements)
)

infeasible_config.animal_requirements.dry_matter = 50.0

# Executa a otimização do problema inviável.
infeasible_result = optimizer.optimize(infeasible_config)

print("\n--- TESTE DE INVIABILIDADE ---")
print(infeasible_result)

# Verifica se a inviabilidade foi identificada.
assert infeasible_result["status"] == "Infeasible"
assert infeasible_result["quantities"] == {}
assert infeasible_result["cost"] is None

print("Teste de inviabilidade aprovado!")

# Validação das restrições de FDN pelo RuFaS original.
original_ndf_lower = RationOptimizer.NDF_constraint_lower(
    decision_vector,
    ration_config,
)

original_ndf_upper = RationOptimizer.NDF_constraint_upper(
    decision_vector,
    ration_config,
)

original_forage_ndf = RationOptimizer.forage_NDF_constraint(
    decision_vector,
    ration_config,
)

print("\n--- VALIDAÇÃO DE FDN ---")

print("FDN mínima:", original_ndf_lower)
print("FDN máxima:", original_ndf_upper)
print("FDN de forragens:", original_forage_ndf)

assert original_ndf_lower >= -tolerance
assert original_ndf_upper >= -tolerance
assert original_forage_ndf >= -tolerance

print("Validação de FDN aprovada!")

# Validação da gordura pelo otimizador original.
original_fat = RationOptimizer.fat_constraint(
    decision_vector,
    ration_config,
)

print("\n--- VALIDAÇÃO DE GORDURA ---")
print("Restrição de gordura:", original_fat)

assert original_fat >= -tolerance

print("Validação de gordura aprovada!")

# Cria um cenário com ingrediente de alto teor de gordura.
high_fat_config = SimpleNamespace(
    **vars(ration_config)
)

# Altera somente o vetor de extrato etéreo do teste.
high_fat_config.EE_list = [12.0, 2.0, 3.0]

# Executa novamente a otimização.
high_fat_result = optimizer.optimize(high_fat_config)

print("\n--- TESTE DE GORDURA ATIVA ---")
print(high_fat_result)

assert high_fat_result["status"] == "Optimal"

# Converte o resultado em vetor de decisão.
high_fat_vector = np.array([
    high_fat_result["quantities"][feed.rufas_id]
    for feed in high_fat_config.feeds_used
], dtype=float)

# Valida a solução pela restrição original.
fat_margin = RationOptimizer.fat_constraint(
    high_fat_vector,
    high_fat_config,
)

print("Folga da restrição de gordura:", fat_margin)

# Verifica se o limite foi respeitado.
assert fat_margin >= -tolerance

# Verifica se a restrição ficou ativa.
assert abs(fat_margin) <= tolerance

print("Teste de gordura ativa aprovado!")

# Validação dos minerais pelo otimizador original.
original_calcium = RationOptimizer.calcium_constraint(
    decision_vector,
    ration_config,
)

original_phosphorus = RationOptimizer.phosphorus_constraint(
    decision_vector,
    ration_config,
)

print("\n--- VALIDAÇÃO DE MINERAIS ---")

print("Restrição de cálcio:", original_calcium)
print("Restrição de fósforo:", original_phosphorus)

assert original_calcium >= -tolerance
assert original_phosphorus >= -tolerance

# Verifica também as folgas esperadas.
assert abs(original_calcium - 0.798) <= tolerance
assert abs(original_phosphorus - 1.366666666666667) <= tolerance

print("Validação de minerais aprovada!")

# Cria um cenário com maior exigência de cálcio.
high_calcium_config = SimpleNamespace(
    **vars(ration_config)
)

high_calcium_config.animal_requirements = SimpleNamespace(
    **vars(ration_config.animal_requirements)
)

high_calcium_config.animal_requirements.calcium = 10.0

# Executa a otimização.
high_calcium_result = optimizer.optimize(
    high_calcium_config
)

print("\n--- TESTE DE CÁLCIO ATIVO ---")
print(high_calcium_result)

assert high_calcium_result["status"] == "Optimal"

# Converte a solução para o formato original do RuFaS.
high_calcium_vector = np.array([
    high_calcium_result["quantities"][feed.rufas_id]
    for feed in high_calcium_config.feeds_used
], dtype=float)

calcium_margin = RationOptimizer.calcium_constraint(
    high_calcium_vector,
    high_calcium_config,
)

print("Folga de cálcio:", calcium_margin)

assert abs(calcium_margin) <= tolerance

print("Teste de cálcio ativo aprovado!")

# Cria um cenário com maior exigência de cálcio.
high_calcium_config = SimpleNamespace(
    **vars(ration_config)
)

high_calcium_config.animal_requirements = SimpleNamespace(
    **vars(ration_config.animal_requirements)
)

high_calcium_config.animal_requirements.calcium = 10.0

# Executa a otimização.
high_calcium_result = optimizer.optimize(
    high_calcium_config
)

# Cria um cenário com maior exigência de fósforo.
high_phosphorus_config = SimpleNamespace(
    **vars(ration_config)
)

high_phosphorus_config.animal_requirements = SimpleNamespace(
    **vars(ration_config.animal_requirements)
)

high_phosphorus_config.animal_requirements.process_based_phosphorus = 30.0

# Executa a otimização.
high_phosphorus_result = optimizer.optimize(
    high_phosphorus_config
)

print("\n--- TESTE DE FÓSFORO ATIVO ---")
print(high_phosphorus_result)

assert high_phosphorus_result["status"] == "Optimal"

high_phosphorus_vector = np.array([
    high_phosphorus_result["quantities"][feed.rufas_id]
    for feed in high_phosphorus_config.feeds_used
], dtype=float)

phosphorus_margin = RationOptimizer.phosphorus_constraint(
    high_phosphorus_vector,
    high_phosphorus_config,
)

print("Folga de fósforo:", phosphorus_margin)

assert abs(phosphorus_margin) <= tolerance

print("Teste de fósforo ativo aprovado!")

print("\n--- COEFICIENTES ENERGÉTICOS NRC ---")

(
    maintenance_coefficients,
    lactation_coefficients,
    growth_coefficients,
) = optimizer._calculate_energy_coefficients(
    ration_config,
    result["quantities"],
)

for i, feed in enumerate(ration_config.feeds_used):

    print(f"\nIngrediente: {feed.rufas_id}")

    print(
        f"NEm: {maintenance_coefficients[i]:.6f}"
    )

    print(
        f"NEl: {lactation_coefficients[i]:.6f}"
    )

    print(
        f"NEg: {growth_coefficients[i]:.6f}"
    )

    (
    reference_feeds,
    discount,
    actual_de,
    actual_me,
) = RationOptimizer._calculate_NE_parameters(
    decision_vector,
    ration_config,
)

# Ofertas calculadas diretamente pelo RuFaS.
original_nem = (
    NutritionSupplyCalculator
    .calculate_actual_maintenance_net_energy(
        feeds=reference_feeds,
        actual_metabolizable_energy=actual_me,
    )
)

original_nel = (
    NutritionSupplyCalculator
    .calculate_actual_lactation_net_energy(
        feeds=reference_feeds,
        actual_metabolizable_energy=actual_me,
        actual_digestible_energy=actual_de,
    )
)

original_neg = (
    NutritionSupplyCalculator
    .calculate_actual_growth_net_energy(
        feeds=reference_feeds,
        actual_metabolizable_energy=actual_me,
    )
)

# Ofertas utilizando os coeficientes lineares.
linear_nem = np.dot(
    maintenance_coefficients,
    decision_vector,
)

linear_nel = np.dot(
    lactation_coefficients,
    decision_vector,
)

linear_neg = np.dot(
    growth_coefficients,
    decision_vector,
)

print("\n--- VALIDAÇÃO ENERGÉTICA NA REFERÊNCIA ---")

print("Desconto nutricional:", discount)

print("NEm original:", original_nem)
print("NEm linear:", linear_nem)

print("NEl original:", original_nel)
print("NEl linear:", linear_nel)

print("NEg original:", original_neg)
print("NEg linear:", linear_neg)

assert abs(original_nem - linear_nem) <= tolerance
assert abs(original_nel - linear_nel) <= tolerance
assert abs(original_neg - linear_neg) <= tolerance

print("Validação dos coeficientes aprovada!")

print("\n--- TESTE DAS RESTRIÇÕES ENERGÉTICAS ---")

# Recupera os coeficientes calculados anteriormente.
energy_coefficients = (
    maintenance_coefficients,
    lactation_coefficients,
    growth_coefficients,
)

# Constrói um novo modelo linear.
energy_model, energy_variables = optimizer._build_model(
    ration_config
)

# Adiciona todas as restrições anteriores.
optimizer._add_dmi_constraints(
    energy_model,
    energy_variables,
    ration_config,
)

optimizer._add_ndf_constraints(
    energy_model,
    energy_variables,
    ration_config,
)

optimizer._add_forage_ndf_constraint(
    energy_model,
    energy_variables,
    ration_config,
)

optimizer._add_fat_constraint(
    energy_model,
    energy_variables,
    ration_config,
)

optimizer._add_mineral_constraints(
    energy_model,
    energy_variables,
    ration_config,
)

# Adiciona as três novas restrições energéticas.
optimizer._add_energy_constraints(
    energy_model,
    energy_variables,
    ration_config,
    energy_coefficients,
)

# Executa o HiGHS.
energy_status = energy_model.solve(optimizer.solver)

print("Status:", pulp.LpStatus[energy_status])

assert energy_status == pulp.LpStatusOptimal

# Recupera o vetor de decisão.
energy_vector = np.array([
    variable.varValue
    for variable in energy_variables
], dtype=float)

print("Quantidades:", energy_vector)
print("Custo:", pulp.value(energy_model.objective))

print("\n--- VALIDAÇÃO ENERGÉTICA ORIGINAL ---")

maintenance_margin = (
    RationOptimizer.NE_maintenance_and_activity_constraint(
        energy_vector,
        ration_config,
    )
)

lactation_margin = RationOptimizer.NE_lactation_constraint(
    energy_vector,
    ration_config,
)

growth_margin = RationOptimizer.NE_growth_constraint(
    energy_vector,
    ration_config,
)

print("Folga de manutenção:", maintenance_margin)
print("Folga de lactação:", lactation_margin)
print("Folga de crescimento:", growth_margin)

assert maintenance_margin >= -tolerance
assert lactation_margin >= -tolerance
assert growth_margin >= -tolerance

print("Restrições energéticas individuais aprovadas!")

print("\n--- TESTE DE ENERGIA TOTAL ---")

# Verifica a dieta de referência pelo modelo original.
reference_margin = RationOptimizer.NE_total_constraint(
    decision_vector,
    ration_config,
)

print("Folga energética da referência:", reference_margin)

# A referência deve apresentar déficit energético.
assert reference_margin < 0

energy_cases = [
    "maintenance",
    "lactation",
    "growth",
]

# Armazena os resultados de cada caso.
energy_results = []

for energy_case in energy_cases:

    print(f"\n--- CASO: {energy_case} ---")

    # Cria um novo problema independente.
    model, variables = optimizer._build_base_model(
        ration_config
    )

    # Adiciona as três restrições energéticas comuns.
    optimizer._add_energy_constraints(
        model,
        variables,
        ration_config,
        energy_coefficients,
    )

    # Adiciona o caso específico de energia total.
    optimizer._add_total_energy_constraint(
        model,
        variables,
        ration_config,
        energy_coefficients,
        energy_case,
    )

    # Resolve o problema linear.
    status = model.solve(optimizer.solver)

    print("Status:", pulp.LpStatus[status])

    # Ignora casos sem solução ótima.
    if status != pulp.LpStatusOptimal:
        continue

    # Recupera a solução encontrada.
    solution_vector = np.array([
        variable.varValue
        for variable in variables
    ], dtype=float)

    cost = pulp.value(model.objective)

    # Ofertas energéticas previstas pelo modelo linear.
    linear_nem = np.dot(
        maintenance_coefficients,
        solution_vector,
    )

    linear_nel = np.dot(
        lactation_coefficients,
        solution_vector,
    )

    linear_neg = np.dot(
        growth_coefficients,
        solution_vector,
    )

    # Maior oferta prevista pelo modelo linear.
    linear_total = max(
        linear_nem,
        linear_nel,
        linear_neg,
    )

    requirement = (
        ration_config.animal_requirements
        .total_energy_requirement
    )

    # Folga prevista pelo modelo linear.
    linear_margin = linear_total - requirement

    # Folga recalculada pelas equações originais.
    original_margin = (
        RationOptimizer.NE_total_constraint(
            solution_vector,
            ration_config,
        )
    )

    # Diferença entre as duas representações.
    approximation_error = (
        linear_margin - original_margin
    )

    print("Quantidades:", solution_vector)
    print("Custo:", cost)
    print("Energia total linear:", linear_total)
    print("Folga linear:", linear_margin)
    print("Folga original:", original_margin)
    print("Erro da aproximação:", approximation_error)

    # A solução deve satisfazer o modelo linear.
    assert linear_margin >= -tolerance

    energy_results.append({
        "case": energy_case,
        "cost": cost,
        "quantities": solution_vector,
        "linear_margin": linear_margin,
        "original_margin": original_margin,
        "approximation_error": approximation_error,
    })

assert energy_results, (
    "Nenhum caso energético apresentou solução ótima."
)

best_linear_result = min(
    energy_results,
    key=lambda result: result["cost"],
)

print("\n--- MELHOR SOLUÇÃO LINEAR ---")

print("Caso:", best_linear_result["case"])
print("Custo:", best_linear_result["cost"])
print("Quantidades:", best_linear_result["quantities"])
print("Folga linear:", best_linear_result["linear_margin"])
print("Folga original:", best_linear_result["original_margin"])

print("Teste dos casos energéticos concluído!")

print("\n--- ANÁLISE DOS DESCONTOS NUTRICIONAIS ---")

# Desconto calculado na dieta de referência.
_, reference_discount, _, _ = (
    RationOptimizer._calculate_NE_parameters(
        decision_vector,
        ration_config,
    )
)

print("Desconto da referência:", reference_discount)

# Analisa as dietas encontradas pelos três LPs.
for case_result in energy_results:

    solution_vector = case_result["quantities"]

    # Recalcula os parâmetros energéticos utilizando
    # a dieta efetivamente encontrada pelo solver.
    _, actual_discount, _, _ = (
        RationOptimizer._calculate_NE_parameters(
            solution_vector,
            ration_config,
        )
    )

    print(f"\nCaso: {case_result['case']}")

    print(
        "Matéria seca:",
        sum(solution_vector),
    )

    print(
        "Desconto fixado:",
        reference_discount,
    )

    print(
        "Desconto original:",
        actual_discount,
    )

    print(
        "Diferença:",
        reference_discount - actual_discount,
    )

    print(
        "Erro energético:",
        case_result["approximation_error"],
    )
    # Validação das quatro restrições energéticas
    # pelas funções originais do RuFaS.
    margins = {
        "maintenance": (
            RationOptimizer
            .NE_maintenance_and_activity_constraint(
                solution_vector,
                ration_config,
            )
        ),

        "lactation": (
            RationOptimizer.NE_lactation_constraint(
                solution_vector,
                ration_config,
            )
        ),

        "growth": (
            RationOptimizer.NE_growth_constraint(
                solution_vector,
                ration_config,
            )
        ),

        "total": (
            RationOptimizer.NE_total_constraint(
                solution_vector,
                ration_config,
            )
        ),
    }

    print("Folgas energéticas originais:")

    for name, margin in margins.items():
        print(f"  {name}: {margin:.8f}")

    energy_feasible = all(
        margin >= -tolerance
        for margin in margins.values()
    )

    print(
        "Todas as restrições energéticas atendidas:",
        energy_feasible,
    )

print("\n--- TESTE DE ATUALIZAÇÃO ITERATIVA ---")

# Número máximo de resoluções lineares.
max_iterations = 20

# Caso energético que desejamos recuperar.
energy_case = "maintenance"

# Dieta de referência inicial.
reference_quantities = result["quantities"].copy()

# Armazena o histórico das iterações.
iteration_history = []

# Indica se encontramos uma solução
# energeticamente viável.
energy_feasible = False

for iteration in range(1, max_iterations + 1):

    print(f"\n--- ITERAÇÃO {iteration} ---")

    # 1. Calcula os coeficientes nutricionais
    # utilizando a referência atual.
    coefficients = optimizer._calculate_energy_coefficients(
        ration_config,
        reference_quantities,
    )

    # 2. Constrói um novo problema linear.
    model, variables = optimizer._build_base_model(
        ration_config
    )

    # 3. Adiciona as restrições energéticas individuais.
    optimizer._add_energy_constraints(
        model,
        variables,
        ration_config,
        coefficients,
    )

    # 4. Adiciona a restrição de energia total
    # correspondente ao caso de manutenção.
    optimizer._add_total_energy_constraint(
        model,
        variables,
        ration_config,
        coefficients,
        energy_case,
    )

    # 5. Resolve o problema linear.
    status = model.solve(optimizer.solver)

    print("Status:", pulp.LpStatus[status])

    if status != pulp.LpStatusOptimal:
        print("Não foi encontrada uma solução ótima.")
        break

    # 6. Recupera as quantidades encontradas.
    solution_quantities = {
        feed.rufas_id: variables[i].varValue
        for i, feed in enumerate(
            ration_config.feeds_used
        )
    }

    # Converte para o formato original do RuFaS.
    solution_vector = np.array([
        solution_quantities[feed.rufas_id]
        for feed in ration_config.feeds_used
    ], dtype=float)

    # Recupera o custo.
    cost = pulp.value(model.objective)

    # 7. Valida as quatro restrições energéticas
    # utilizando as equações não lineares originais.
    margins = {
        "maintenance": (
            RationOptimizer
            .NE_maintenance_and_activity_constraint(
                solution_vector,
                ration_config,
            )
        ),

        "lactation": (
            RationOptimizer.NE_lactation_constraint(
                solution_vector,
                ration_config,
            )
        ),

        "growth": (
            RationOptimizer.NE_growth_constraint(
                solution_vector,
                ration_config,
            )
        ),

        "total": (
            RationOptimizer.NE_total_constraint(
                solution_vector,
                ration_config,
            )
        ),
    }

    # Recalcula o desconto da solução encontrada.
    _, actual_discount, _, _ = (
        RationOptimizer._calculate_NE_parameters(
            solution_vector,
            ration_config,
        )
    )

    # Verifica a viabilidade energética.
    energy_feasible = all(
        np.isfinite(margin) and margin >= -tolerance
        for margin in margins.values()
    )

    # Armazena os resultados da iteração.
    iteration_history.append({
        "iteration": iteration,
        "cost": cost,
        "quantities": solution_quantities.copy(),
        "discount": actual_discount,
        "margins": margins,
        "feasible": energy_feasible,
    })

    print("Quantidades:", solution_quantities)
    print("Matéria seca:", sum(solution_vector))
    print("Custo:", cost)
    print("Desconto original:", actual_discount)
    print("Folga energética total:", margins["total"])
    print("Energeticamente viável:", energy_feasible)

    # 8. Encerra se todas as restrições
    # energéticas originais forem atendidas.
    if energy_feasible:
        print("Solução energeticamente viável encontrada!")
        break

    # 9. Utiliza a solução encontrada como
    # nova dieta de referência.
    reference_quantities = solution_quantities.copy()

print("\n--- HISTÓRICO DAS ITERAÇÕES ---")

print(
    f"{'Iteração':>8} "
    f"{'Custo':>12} "
    f"{'Desconto':>12} "
    f"{'Folga total':>15} "
    f"{'Viável':>8}"
)

for item in iteration_history:

    print(
        f"{item['iteration']:>8} "
        f"{item['cost']:>12.6f} "
        f"{item['discount']:>12.8f} "
        f"{item['margins']['total']:>15.10f} "
        f"{str(item['feasible']):>8}"
    )

if energy_feasible:

    print("\nSolução energeticamente viável encontrada.")

    print(
        "Número de iterações:",
        len(iteration_history),
    )

    print(
        "Custo final:",
        iteration_history[-1]["cost"],
    )

    print(
        "Dieta final:",
        iteration_history[-1]["quantities"],
    )

else:

    print(
        "\nNão foi encontrada uma solução "
        "energeticamente viável dentro do limite."
    )

print("\n--- TESTE DO MÉTODO DE VALIDAÇÃO ---")

# Valida a solução da primeira iteração.
initial_feasible, initial_margins = (
    optimizer._validate_energy_constraints(
        ration_config,
        iteration_history[0]["quantities"],
    )
)

# Valida a solução da última iteração.
final_feasible, final_margins = (
    optimizer._validate_energy_constraints(
        ration_config,
        iteration_history[-1]["quantities"],
    )
)

print("Primeira solução viável:", initial_feasible)
print("Folgas iniciais:", initial_margins)

print("Última solução viável:", final_feasible)
print("Folgas finais:", final_margins)

assert not initial_feasible
assert final_feasible

print("Método de validação aprovado!")

print("\n--- TESTE DO MÉTODO ITERATIVO ---")

iterative_result = optimizer._solve_energy_case(
    ration_config=ration_config,
    reference_quantities=result["quantities"],
    energy_case="maintenance",
    max_iterations=20,
    tolerance=tolerance,
)

print("Status:", iterative_result["status"])
print("Status do solver:", iterative_result["solver_status"])
print("Caso:", iterative_result["case"])
print("Iterações:", iterative_result["iterations"])
print("Custo:", iterative_result["cost"])
print("Quantidades:", iterative_result["quantities"])

assert iterative_result["status"] == "EnergyFeasible"

# Verifica a solução utilizando o método original
# de validação energética.
feasible, margins = optimizer._validate_energy_constraints(
    ration_config,
    iterative_result["quantities"],
    tolerance,
)

print("Folgas energéticas:", margins)

assert feasible

# Compara com o experimento iterativo anterior.
assert abs(
    iterative_result["cost"]
    - iteration_history[-1]["cost"]
) <= tolerance

print("Método iterativo aprovado!")

print("\n--- TESTE DO LIMITE DE ITERAÇÕES ---")

limited_result = optimizer._solve_energy_case(
    ration_config=ration_config,
    reference_quantities=result["quantities"],
    energy_case="maintenance",
    max_iterations=1,
    tolerance=tolerance,
)

print("Status:", limited_result["status"])
print("Iterações:", limited_result["iterations"])
print("Quantidades:", limited_result["quantities"])

assert limited_result["status"] == "IterationLimit"
assert limited_result["iterations"] == 1
assert limited_result["quantities"] == {}
assert limited_result["cost"] is None

print("Teste do limite de iterações aprovado!")

print("\n--- TESTE DA OTIMIZAÇÃO ENERGÉTICA COMPLETA ---")

energy_optimization_result = optimizer.optimize_with_energy(
    ration_config=ration_config,
    max_iterations=20,
    tolerance=tolerance,
)

print("Status:", energy_optimization_result["status"])

assert (
    energy_optimization_result["status"]
    == "EnergyFeasible"
)

print("Caso selecionado:", energy_optimization_result["case"])
print("Custo:", energy_optimization_result["cost"])
print("Quantidades:", energy_optimization_result["quantities"])
print("Iterações do caso:", energy_optimization_result["iterations"])
print("Total de iterações:", energy_optimization_result["total_iterations"])

# Inclui a resolução inicial da dieta de referência.
print(
    "Total de LPs resolvidos:",
    energy_optimization_result["total_iterations"] + 1,
)

print("\n--- COMPARAÇÃO DOS CASOS ---")

for case_result in energy_optimization_result["cases"]:

    print(
        f"Caso: {case_result['case']} | "
        f"Status: {case_result['status']} | "
        f"Custo: {case_result['cost']} | "
        f"Iterações: {case_result['iterations']}"
    )

# Verifica se os três casos foram avaliados.
assert len(energy_optimization_result["cases"]) == 3

# Verifica se foi selecionado o caso esperado.
assert energy_optimization_result["case"] == "maintenance"

# Compara com o experimento iterativo anterior.
assert abs(
    energy_optimization_result["cost"]
    - iterative_result["cost"]
) <= tolerance

# Valida novamente a dieta selecionada.
feasible, margins = optimizer._validate_energy_constraints(
    ration_config,
    energy_optimization_result["quantities"],
    tolerance,
)

print("\nFolgas energéticas finais:")

for name, margin in margins.items():
    print(f"{name}: {margin:.10f}")

assert feasible

print("Otimização energética completa aprovada!")

print("\n--- TESTE DE REFERÊNCIA INVIÁVEL ---")

# Copia a configuração original.
failed_config = SimpleNamespace(
    **vars(ration_config)
)

# Copia as exigências para não modificar o original.
failed_config.animal_requirements = SimpleNamespace(
    **vars(ration_config.animal_requirements)
)

# Define uma exigência de matéria seca inviável.
failed_config.animal_requirements.dry_matter = 50.0

failed_result = optimizer.optimize_with_energy(
    ration_config=failed_config,
    max_iterations=20,
    tolerance=tolerance,
)

print("Status:", failed_result["status"])
print("Quantidades:", failed_result["quantities"])
print("Iterações:", failed_result["total_iterations"])

assert failed_result["status"] == "ReferenceFailed"
assert failed_result["quantities"] == {}
assert failed_result["cost"] is None
assert failed_result["total_iterations"] == 0

print("Teste de referência inviável aprovado!")

