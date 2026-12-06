# 01 — Modelo original do RuFaS

## Formulação por baia
Para uma tentativa de formulação, sejam $I$ os ingredientes disponíveis e $x_i$ a quantidade de matéria seca (kg/animal/dia). Os requisitos são calculados pelos módulos nutricionais do RuFaS para os animais, e a média da baia é utilizada no otimizador: $R_j=\frac1N\sum_{a=1}^N R_{ja}$ para uma baia populada. As exigências e o peso médio são parâmetros da tentativa, podendo mudar entre tentativas ou dias.

$$\min_x Z(x)=\sum_{i\in I} c_i x_i$$

$$g_j(x)\geq0,\qquad l_i\leq x_i\leq u_i.$$

$c_i$ é o preço por kg MS, $l_i,u_i$ são os limites efetivos de inclusão, e $g_j$ é a margem nutricional. A função objetivo é linear; as funções de oferta energética e proteica tornam o problema geral não linear. Não se maximiza leite diretamente.

## Origem no código
`ration_optimizer.py` contém a classe `RationConfig` efetivamente instanciada por `attempt_optimization()`, distinta da classe homônima do arquivo `ration_config.py`. Os preços vêm de `feed.purchase_cost`; os limites de `feed.lower_limit` e `feed.limit`. Os ingredientes são ordenados por ID. A inicialização do SLSQP usa a dieta anterior, se disponível, ou um vetor com primeiro elemento 1 e restantes aleatórios entre 0 e 10, ajustado aos limites. Quando a dieta é definida pelo usuário, os limites são construídos a partir da participação alvo, tolerância e consumo de referência, e recortados aos limites do alimento.

## Restrições NRC
| Restrição | LAC_COW | GROWING / CLOSE_UP / GROWING_AND_CLOSE_UP |
|---|---|---|
| Energia total (máximo das três ofertas) | Sim | Não |
| Manutenção + atividade | Sim | Sim |
| Lactação + gestação | Sim | Não |
| Crescimento | Sim | Sim |
| Cálcio mínimo | Sim | Sim |
| Fósforo mínimo | Sim | Sim |
| Proteína metabolizável mínima e máxima | 2 | 2 |
| FDN mínima e máxima | 2 | 2 |
| FDN de forragem mínima | Sim | Sim |
| Gordura máxima | Sim | Sim |
| Matéria seca mínima e máxima | 2 | 2 |
| Total | 14 | 12 |

Os limites de inclusão são adicionais. O limite inferior de consumo usa a exigência atual, e o superior usa a exigência inicial fornecida à tentativa. A proteína superior usa a exigência inicial multiplicada pelo fator 1,5. O fósforo usa o maior entre as duas exigências calculadas pelo modelo. As equações completas são detalhadas nos capítulos 03–05.

## SLSQP
A chamada `scipy.optimize.minimize(..., method="SLSQP", bounds=bounds, constraints=constraints_to_use, args=ration_config)` resolve o problema original. Conceitualmente, métodos SQP constroem subproblemas quadráticos locais com aproximações das restrições:

$$\min_d \nabla Z(x^k)^Td+\tfrac12 d^TB_kd$$
$$g_j(x^k)+\nabla g_j(x^k)^Td\geq0,\quad l-x^k\leq d\leq u-x^k.$$

Esta é uma descrição teórica, não uma reprodução de todos os detalhes internos do SciPy. Não há garantia geral de ótimo global do NLP. A versão comparada é a integração atual do SLSQP, instrumentada; não deve ser chamada de cópia upstream intocada.

**Fontes de implementação:** `ration_optimizer.py`, `set_constraints`, `objective`, `attempt_optimization`, `_build_bounds`, `_build_bounds_user_defined_ration`, `_select_constraints`; `pen.py`, `average_nutrition_requirements`; `nrc_requirements_calculator.py`.
