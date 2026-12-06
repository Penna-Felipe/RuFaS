# 04 — Restrições energéticas NRC

## 1. Origem e notação

As exigências energéticas são calculadas pelo RuFaS, especialmente em `NRCRequirementsCalculator`. Para uma tentativa de formulação elas são parâmetros fixos, embora possam mudar entre dias e novas tentativas. O projeto não substitui os cálculos fisiológicos.

Denote por $D(x)=\sum_i x_i>0$ o consumo de MS (kg/animal/dia), por $W>0$ o peso corporal médio (kg), por $t_i$ o percentual de TDN (nutrientes digestíveis totais), por $DE_i$ a energia digestível original (Mcal/kg MS) e por $e_i$ o percentual de extrato etéreo.

## 2. Desconto energético dependente da dieta

### Equação original

`NutritionSupplyCalculator.calculate_nutrient_intake_discount()` calcula:

$$T(x)=\sum_i\frac{t_i}{100}x_i,$$
$$q(x)=100\frac{T(x)}{D(x)}.$$

$T$ é a quantidade de TDN (kg/dia); $q$ é a concentração percentual. Para consumo nulo, o código atribui zero a $q$.

Se $q(x)<60$ ou $T(x)<0{,}035W^{0{,}75}$, o desconto $\delta(x)$ vale 1. Nos demais casos:

$$H(x)=\frac{T(x)}{0{,}035(0{,}96W)^{0{,}75}},$$

$$\delta(x)=\max\left(0{,}6,\frac{q(x)-(0{,}18q(x)-10{,}3)(H(x)-1)}{q(x)}\right).$$

O valor 0,6 vem de `MINIMUM_TDN_DISCOUNT`. A fórmula reproduz o código; não se acrescenta um limite superior que ele não impõe.

### Origem da não linearidade

O desconto depende da razão entre somas de variáveis, de produtos de expressões dependentes de $x$ e de condições por partes. Logo, os valores de energia por ingrediente não são constantes em relação à dieta.

## 3. Energia digestível e metabolizável

O RuFaS calcula:

$$DE_i^*(x)=DE_i\delta(x).$$

A energia metabolizável efetiva $M_i(x)$ é definida por:

$$M_i(x)=\begin{cases}
0 & \text{mineral}\\
DE_i & \text{suplemento de gordura}\\
1{,}01DE_i^*(x)-0{,}45+0{,}0046(e_i-3) & e_i\ge3\\
1{,}01DE_i^*(x)-0{,}45 & \text{demais casos}.
\end{cases}$$

As condições são avaliadas na ordem do código: mineral, suplemento de gordura, teor de extrato etéreo. Os atributos do alimento são fixos, mas $DE_i^*$ depende da dieta.

## 4. Energia líquida por finalidade

### Manutenção

`calculate_actual_maintenance_net_energy()` utiliza o coeficiente unitário

$$m_i(x)=\begin{cases}
0 & \text{mineral}\\
0{,}8M_i(x) & \text{suplemento de gordura}\\
1{,}37M_i(x)-0{,}138M_i(x)^2+0{,}0105M_i(x)^3-1{,}12 & \text{outros}.
\end{cases}$$

A oferta da dieta é $S_m(x)=\sum_i m_i(x)x_i$.

### Crescimento

`calculate_actual_growth_net_energy()`:

$$g_i(x)=\begin{cases}
0 & \text{mineral}\\
0{,}55M_i(x) & \text{suplemento de gordura}\\
1{,}42M_i(x)-0{,}174M_i(x)^2+0{,}0122M_i(x)^3-1{,}65 & \text{outros}.
\end{cases}$$

$$S_g(x)=\sum_i g_i(x)x_i.$$

### Lactação

`calculate_actual_lactation_net_energy()`:

$$\ell_i(x)=\begin{cases}
0 & \text{mineral}\\
0{,}8DE_i^*(x) & \text{suplemento de gordura}\\
0{,}703M_i(x)-0{,}19+
\frac{0{,}097M_i(x)+0{,}19}{97}(e_i-3) & e_i\ge3\\
0{,}703M_i(x)-0{,}19 & \text{demais casos}.
\end{cases}$$

$$S_\ell(x)=\sum_i\ell_i(x)x_i.$$

As três ofertas são expressas em Mcal/animal/dia. Os polinômios de manutenção e crescimento são não lineares em $M_i(x)$, e as ofertas multiplicam coeficientes dependentes da dieta pelas próprias quantidades.

## 5. Restrições energéticas originais

Denote as exigências de manutenção, atividade, crescimento, lactação, gestação e total por $R_m,R_a,R_g,R_\ell,R_p,R_T$.

$$S_m(x)\ge R_m+R_a,$$
$$S_g(x)\ge R_g,$$
$$S_\ell(x)\ge R_\ell+R_p,$$
$$\max(S_m(x),S_g(x),S_\ell(x))\ge R_T.$$

As duas últimas restrições são aplicadas à categoria `LAC_COW` no modelo NRC. As demais categorias suportadas mantêm manutenção/atividade e crescimento. Esta seleção reproduz o código, não uma nova prescrição nutricional.

**Importante:** a energia total é o máximo das três ofertas, conforme `NE_total_constraint()`, não a soma delas. $R_T$ é a propriedade `total_energy_requirement` do RuFaS.

## 6. Aproximação por fixação dos coeficientes

### Etapa 1 — Escolha da referência

Na iteração $k$, seja $r^{(k)}$ um vetor de quantidades de referência com consumo positivo.

### Etapa 2 — Avaliação das equações originais

Calcula-se $\delta^{(k)}=\delta(r^{(k)})$, depois $DE_i^{*,(k)}$, $M_i^{(k)}$ e os coeficientes unitários:

$$m_i^{(k)}=m_i(r^{(k)}),\qquad
g_i^{(k)}=g_i(r^{(k)}),\qquad
\ell_i^{(k)}=\ell_i(r^{(k)}).$$

### Etapa 3 — Fixação durante o subproblema

Esses números são tratados como constantes na resolução atual. Para um novo vetor de decisão $x$:

$$\widehat S_m^{(k)}(x)=\sum_i m_i^{(k)}x_i,$$
$$\widehat S_g^{(k)}(x)=\sum_i g_i^{(k)}x_i,$$
$$\widehat S_\ell^{(k)}(x)=\sum_i\ell_i^{(k)}x_i.$$

As ofertas aproximadas coincidem com as originais na referência, mas não necessariamente fora dela. Por exemplo,

$$S_m(x)-\widehat S_m^{(k)}(x)=\sum_i[m_i(x)-m_i^{(k)}]x_i.$$

Não se trata de uma expansão de Taylor: não são utilizadas derivadas dos coeficientes. Tampouco se garante que a aproximação subestime ou superestime a oferta original.

### Etapa 4 — Restrições lineares finais

$$\boxed{\sum_i m_i^{(k)}x_i\ge R_m+R_a}$$
$$\boxed{\sum_i g_i^{(k)}x_i\ge R_g}$$
$$\boxed{\sum_i \ell_i^{(k)}x_i\ge R_\ell+R_p}$$

A terceira é aplicada somente à lactação.

## 7. Decomposição da restrição de energia total

Com os coeficientes fixos, permanece uma restrição envolvendo o máximo:

$$\max(\widehat S_m,\widehat S_g,\widehat S_\ell)\ge R_T.$$

Matematicamente, isso equivale à disjunção:

$$\widehat S_m\ge R_T\quad\lor\quad\widehat S_g\ge R_T\quad\lor\quad\widehat S_\ell\ge R_T.$$

Em vez de impor as três simultaneamente (o que restringiria indevidamente o problema), são construídos três casos:

| Caso | Restrição adicional |
|---|---|
| `maintenance` | $\sum_i m_i^{(k)}x_i\ge R_T$ |
| `lactation` | $\sum_i \ell_i^{(k)}x_i\ge R_T$ |
| `growth` | $\sum_i g_i^{(k)}x_i\ge R_T$ |

A união dos conjuntos viáveis desses casos equivale ao conjunto da restrição de máximo **para coeficientes fixos comuns**. Não é necessário impor que o componente selecionado seja maior que os outros: basta que ele atenda à exigência total.

A decomposição evita variáveis binárias. Quando as referências evoluem de maneira independente, a equivalência da união vale apenas para um conjunto comum de coeficientes, não para todo o algoritmo não linear.

## 8. Implementação e validação

`linear/nrc/energy.py`:

1. `calculate_energy_coefficients()` usa `_calculate_NE_parameters()` na dieta de referência.
2. Calcula a energia de cada ingrediente isolado em 1 kg MS, usando os valores de DE e ME obtidos para a referência completa.
3. `add_energy_constraints()` constrói produtos escalares lineares com `pulp.lpDot`.
4. `add_total_energy_constraint()` seleciona um caso de energia total.
5. `validate_energy_constraints()` recalcula as margens pelas funções originais `NE_*_constraint`, usando o vetor candidato completo.

```python
model += (
    pulp.lpDot(maintenance, variables)
    >= requirements.maintenance_energy + requirements.activity_energy,
    "Maintenance_Activity_Energy_Minimum",
)
```

A validação energética exige margens finitas e maiores ou iguais a $-\varepsilon$, sendo $\varepsilon=10^{-6}$ o padrão da função. Uma solução ótima do LP não é automaticamente uma dieta válida. Os coeficientes podem ser atualizados e novos LPs resolvidos; não existe garantia de ótimo global do problema original.

## 9. Referências e rastreabilidade

- `nutrition_supply_calculator.py`: desconto, DE/ME, energias líquidas; referências internas `[AN.SUP.1.1]` a `[AN.SUP.8.1]`.
- `ration_optimizer.py`: `_calculate_NE_parameters`, `NE_total_constraint`, `NE_maintenance_and_activity_constraint`, `NE_growth_constraint`, `NE_lactation_constraint`.
- `linear/nrc/energy.py`, `linear/nrc/categories.py`, `linear/nrc/model.py`: implementação da adaptação.
- NRC (2001), *Nutrient Requirements of Dairy Cattle: Seventh Revised Edition*, DOI: https://doi.org/10.17226/9825, citado pelo código original. Os identificadores AN.SUP são referências internas do RuFaS, não números de equações confirmados do livro.

As equações acima transcrevem a implementação fornecida. A checagem independente da correspondência com o texto do NRC permanece pendente.
