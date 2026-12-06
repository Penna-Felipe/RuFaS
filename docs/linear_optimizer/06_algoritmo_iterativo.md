# 06 — Algoritmo iterativo e validação

## 1. Inicialização e dieta de referência

O método efetivamente chamado pelo adaptador do RuFaS é `LinearRationOptimizer.optimize_nrc()`. A referência inicial é obtida por `optimize()`, que resolve o modelo básico de menor custo, sem restrições energéticas e proteicas. Seja $B$ o conjunto definido pelos limites individuais e pelas oito restrições básicas do capítulo 03:

$$r^{(0)}\in\arg\min_{x\in B} c^Tx.$$

A referência não é necessariamente uma dieta nutricionalmente completa. Se o LP não retornar `Optimal`, o algoritmo retorna `ReferenceFailed`, sem iniciar os casos. A inicialização linear não usa o vetor inicial aleatório do SLSQP.

## 2. Enumeração dos casos

Para lactação, o conjunto de casos é o produto cartesiano de `maintenance`, `lactation`, `growth` com `tdn`, `rdp`: seis combinações. Para as demais categorias suportadas, o caso energético é `not_applicable`, resultando em duas combinações proteicas. Todos começam com uma cópia da mesma referência inicial. As restrições individuais de energia aplicáveis permanecem em cada caso.

## 3. Construção e resolução dos subproblemas

Para o caso $s$ e a iteração $k$, seja $r^{(k)}$ a referência. Calculam-se os coeficientes proteicos com `calculate_protein_coefficients()` e os energéticos com `build_nrc_model()` (que chama `calculate_energy_coefficients()`). Os coeficientes proteicos são passados explicitamente ao construtor, evitando recalculá-los dentro do mesmo LP. Ambos são atualizados a cada iteração; não permanecem fixos durante todo o caso.

$$x_s^{(k)}\in\arg\min_x\{c^Tx:x\in B,\ A_s(r^{(k)})x\ge b_s\}.$$

A notação matricial inclui as restrições de energia, proteína e regime microbiano, com sinais reorganizados quando necessário. `solve_model()` utiliza `pulp.HiGHS(msg=False)` e somente extrai quantidades e custo se o status for `Optimal`. Não há arredondamento das quantidades nesse fluxo. O método `_round_quantities()` ainda existe na classe, mas não é chamado por `optimize_nrc()` nem `_solve_nrc_case()`.

## 4. Atualização e refinamento

Após cada LP ótimo, a candidata é avaliada pelas equações originais. O algoritmo registra custo, quantidades, margens, referência e diagnósticos proteicos. O erro de aproximação proteica é a oferta original menos a oferta aproximada (g/dia), usando os mesmos coeficientes fixados para comparar referência e candidata. Esse erro é diagnóstico, não critério de parada.

Se a candidata é válida e seu custo é menor que o melhor custo válido registrado, ela substitui a incumbente. A primeira iteração válida é registrada como $k_f$. O orçamento padrão é de três iterações adicionais após $k_f$, respeitando o limite total de 20 por caso. Se não houver encerramento, a referência é atualizada por substituição direta:

$$r^{(k+1)}=x_s^{(k)}.$$

A atualização ocorre mesmo quando a candidata é válida, e mesmo quando ela não melhora a incumbente. Se uma iteração posterior não for ótima, o caso termina preservando a melhor solução válida anterior, quando existente.

Se $V_k$ é o conjunto de candidatas válidas observadas até a iteração $k$, a incumbente satisfaz:

$$C_k^*=\min_{x\in V_k}c^Tx.$$

Uma vez existente, o custo da incumbente é não crescente. Isso não implica que os custos das candidatas sejam monotônicos, nem garante convergência da referência.

## 5. Pseudocódigo da implementação atual

```text
resolver LP básico para obter referência inicial
se status != Optimal: retornar ReferenceFailed
para cada caso energético aplicável:
    para cada regime proteico (tdn, rdp):
        referência = cópia da referência inicial
        melhor = nenhuma; primeira_viável = nenhuma
        para k = 1 até 20:
            calcular coeficientes proteicos na referência
            diagnosticar aproximação na referência
            construir LP NRC (calcular coeficientes energéticos)
            resolver LP com HiGHS
            se status != Optimal:
                registrar falha no histórico
                interromper caso
            recuperar candidata e custo sem arredondamento
            diagnosticar aproximação proteica na candidata
            validar candidata pelas equações originais e limites
            registrar histórico
            se válida:
                se primeira_viável ausente: primeira_viável = k
                se melhor ausente ou custo < melhor.custo:
                    guardar candidata como melhor
            se primeira_viável existe e k - primeira_viável >= 3:
                interromper caso
            referência = cópia da candidata
        retornar melhor do caso, se existir, e histórico
selecionar menor custo entre os melhores válidos de todos os casos
se nenhum válido: retornar NoValidatedSolution
```

O pseudocódigo usa os valores padrão da implementação, não uma promessa de convergência. Não há teste de norma da diferença entre referências, gradiente, redução relativa de custo ou erro proteico para encerrar o laço. Um caso com primeira solução válida na iteração 2 pode executar até a iteração 5; se a primeira for na 19, pode executar somente mais uma.

## 6. Contabilização e estados

`total_iterations` soma as iterações executadas nos casos, inclusive uma resolução que termine sem status ótimo. `total_lp_solves = 1 + total_iterations` inclui a referência. Em uma chamada normal com limite 20, são no máximo 121 LPs em lactação (1 + 6 × 20) ou 41 nas demais categorias (1 + 2 × 20). Esses limites são por tentativa do otimizador, não por dia ou simulação inteira; exceções podem interromper o fluxo antes da geração do resultado.

| Estado | Significado |
|---|---|
| `ReferenceFailed` | LP básico sem status ótimo |
| `NutrientFeasible` | Melhor candidata validada disponível |
| `IterationLimit` | Caso esgotou iterações sem candidata válida e último LP ótimo |
| `NoValidatedSolution` | Caso interrompido por LP não ótimo sem incumbente, ou nenhum caso validado no resultado global |

O resultado do caso guarda `first_feasible_iteration`, `best_iteration`, `iterations` e `history` quando existe solução válida. O retorno global guarda os casos e os totais; `iterations` global indica a duração do caso selecionado, não o número total de LPs.

## Validação
Para cada margem original $g_j(x)$, exige-se valor finito e $g_j(x)\geq-\varepsilon_j$. As tolerâncias padrão em `validate_solution()` são $10^{-6}$ para limites, restrições básicas, energia e proteína; cada margem conserva a unidade original. Não se trata de uma tolerância relativa nem de uma garantia clínica.

Os IDs devem coincidir exatamente com os esperados. As margens dos limites são $x_i-l_i$ e $u_i-x_i$. Se os limites falharem, a validação retorna antecipadamente. O consumo deve ser finito e positivo. Em seguida são avaliadas as oito restrições básicas e todas as energéticas/proteicas aplicáveis com as funções originais. A aprovação exige todas as etapas.

## Diagnóstico e retorno
`select_diagnostic_candidate()` percorre históricos de casos, exclui registros sem dados ou não finitos, e minimiza lexicograficamente (número de margens inferiores a $-10^{-6}$, custo). É uma escolha diagnóstica, não uma solução aprovada. Uma validação interrompida pode ter margens incompletas, portanto esse escore não é uma medida absoluta de inviabilidade.

O adaptador `RationOptimizer._attempt_linear_optimization()` converte o resultado para `OptimizeResult`, com `success=True` exclusivamente para `NutrientFeasible`. Se não houver candidata, usa o vetor inicial apenas como placeholder, sem custo. Registra `solution_source`, `total_lp_solves` e resultado linear. O status de falha de um LP ou do algoritmo não prova inviabilidade do problema original.

**Fontes de implementação:** `otimizador_alimentar_linear.py`, métodos `optimize`, `_solve_nrc_case`, `optimize_nrc` (versão fornecida, linhas 673–1067); `linear/model.py`, `linear/solver.py`, `linear/validation.py`, `linear/diagnostics.py`, `linear/nrc/model.py`, `linear/nrc/categories.py`, `linear/nrc/protein.py`, `ration_optimizer.py`. Os métodos `optimize_with_energy` e `_solve_energy_case` permanecem como etapas anteriores, sem proteína, e não constituem o fluxo completo utilizado pelo adaptador.
