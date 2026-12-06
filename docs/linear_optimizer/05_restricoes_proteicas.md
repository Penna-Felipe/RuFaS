# 05 — Restrições de proteína metabolizável NRC

## 1. Formulação original

O RuFaS calcula proteína metabolizável (PM, g/animal/dia) a partir de três componentes: proteína microbiana metabolizável, proteína não degradada no rúmen digestível e proteína endógena metabolizável.

Seja $x_i$ a quantidade de MS, $D=\sum_i x_i>0$, $W>0$ o peso corporal, $t_i$ o TDN percentual e $\delta(x)$ o desconto nutricional descrito no documento 04.

## 2. Taxa de passagem

Defina $C$ como o conjunto dos ingredientes concentrados.

$$q_C(x)=100\frac{\sum_{i\in C}x_i}{D(x)},\qquad b(x)=100\frac{D(x)}{W}.$$

$q_C$ é a proporção de concentrados em percentual; $b$ é o consumo como percentual do peso corporal.

A taxa de passagem $K_{p,i}(x)$, em %/h, é calculada no RuFaS por:

$$K_{p,i}(x)=\begin{cases}
2{,}904+1{,}375b-0{,}02q_C & \text{concentrado}\\
3{,}362+0{,}479b-0{,}017f_i-0{,}007q_C & \text{forragem seca}\\
3{,}054+0{,}614b & \text{is\_wetforage verdadeiro}\\
0 & \text{outros}.
\end{cases}$$

$f_i$ é a FDN percentual. As condições seguem a ordem do código de `_calculate_protein_passage_rates()`.

## 3. Proteína degradável e não degradável no rúmen

Sejam $CP_i$ a proteína bruta em percentual da MS, $A_i$ e $B_i$ as frações A e B da proteína bruta expressas em percentual, e $K_{d,i}$ a taxa de degradação da fração B.

A concentração de proteína degradável no rúmen (PDR/RDP) é:

$$r_i(x)=\begin{cases}
CP_i\left(\frac{A_i}{100}+\frac{B_i}{100}\frac{K_{d,i}}{K_{d,i}+K_{p,i}(x)}\right)
& K_{p,i}(x)>-K_{d,i}\\
0 & \text{caso contrário}.
\end{cases}$$

A condição é a guarda usada na implementação original. A proteína não degradável no rúmen (PNDR/RUP) é:

$$u_i(x)=CP_i-r_i(x).$$

Ambas são expressas em percentual da MS. A não linearidade aparece no denominador dependente da taxa de passagem, que depende do próprio vetor de decisão.

## 4. Produção de proteína microbiana

A oferta de TDN corrigida é:

$$T^*(x)=\sum_i x_i\frac{t_i\delta(x)}{100}.$$

A oferta de PDR em kg é:

$$RDP(x)=\sum_i x_i\frac{r_i(x)}{100}.$$

O calculador original utiliza dois potenciais de síntese microbiana em g/dia:

$$M_T(x)=1000(0{,}13)T^*(x),$$
$$M_R(x)=1000(0{,}85)RDP(x).$$

A produção é limitada pelo menor dos dois potenciais. A fração metabolizável é:

$$PM_{\text{microbiana}}(x)=0{,}64\min(M_T(x),M_R(x)).$$

## 5. PNDR digestível e proteína endógena

Seja $d_i$ a digestibilidade percentual da PNDR (`dRUP`).

$$PM_{\text{PNDR}}(x)=1000\sum_i x_i\frac{u_i(x)}{100}\frac{d_i}{100}.$$

A contribuição endógena é:

$$PM_{\text{endógena}}(x)=0{,}4\cdot11{,}8D(x)=4{,}72D(x).$$

Logo, a oferta original total é:

$$\boxed{PM(x)=0{,}64\min(M_T(x),M_R(x))+PM_{\text{PNDR}}(x)+4{,}72D(x)}.$$

Os fatores são os empregados pelo código original. O termo endógeno já é linear.

## 6. Restrições originais

Sejam $R_a$ a exigência atual de PM, $R_0$ a exigência inicial e $\beta=1{,}5$ o fator máximo do RuFaS.

$$PM(x)-R_a\ge0,$$
$$\beta R_0-PM(x)\ge0.$$

Portanto:

$$R_a\le PM(x)\le\beta R_0.$$

A distinção entre exigência inicial e atual é preservada no otimizador. O avaliador nutricional posterior (`NutritionEvaluator`) utiliza a exigência corrente no cálculo de seu limite superior; não se deve confundir essa avaliação com a restrição do problema de otimização.

## 7. Aproximação por fixação de coeficientes

### Etapa 1 — Avaliar a referência

Na iteração $k$, para a dieta de referência $r^{(k)}$, calcula-se o desconto, a proporção de concentrados, as taxas de passagem, a PDR e a PNDR. O código exige consumo e peso corporal positivos e finitos.

### Etapa 2 — Construir coeficientes unitários

Defina, em g/kg MS:

$$a_i^{(k)}=1000(0{,}13)\frac{t_i\delta(r^{(k)})}{100},$$
$$b_i^{(k)}=1000(0{,}85)\frac{r_i(r^{(k)})}{100},$$
$$c_i^{(k)}=1000\frac{u_i(r^{(k)})}{100}\frac{d_i}{100},$$
$$h_i=4{,}72.$$

Aqui $c_i^{(k)}$ é um coeficiente proteico local, não o preço da função objetivo.

### Etapa 3 — Formar expressões lineares

$$A(x)=\sum_i a_i^{(k)}x_i,\quad B(x)=\sum_i b_i^{(k)}x_i,$$
$$U(x)=\sum_i c_i^{(k)}x_i,\quad H(x)=\sum_i h_ix_i.$$

Com os coeficientes fixados, a oferta aproximada fica:

$$\widehat{PM}^{(k)}(x)=0{,}64\min(A(x),B(x))+U(x)+H(x).$$

Ainda resta a função mínimo. A aproximação por coeficientes congelados não é uma expansão de Taylor.

## 8. Decomposição em regimes proteicos

A função mínimo pode ser representada exatamente por dois regimes para um conjunto fixo de coeficientes.

### Caso 1 — Limitado por TDN (`tdn`)

Se $A(x)\le B(x)$, então $\min(A,B)=A$. Impõe-se:

$$\boxed{\sum_i(a_i^{(k)}-b_i^{(k)})x_i\le0}$$

A oferta proteica nesse regime é linear:

$$\widehat{PM}_T^{(k)}(x)=\sum_i(0{,}64a_i^{(k)}+c_i^{(k)}+h_i)x_i.$$

Assim, as duas restrições são:

$$\boxed{\sum_i(0{,}64a_i^{(k)}+c_i^{(k)}+h_i)x_i\ge R_a}$$
$$\boxed{\sum_i(0{,}64a_i^{(k)}+c_i^{(k)}+h_i)x_i\le\beta R_0}$$

### Caso 2 — Limitado por PDR (`rdp`)

Se $B(x)\le A(x)$, então $\min(A,B)=B$. Impõe-se:

$$\boxed{\sum_i(b_i^{(k)}-a_i^{(k)})x_i\le0}$$

E:

$$\boxed{\sum_i(0{,}64b_i^{(k)}+c_i^{(k)}+h_i)x_i\ge R_a}$$
$$\boxed{\sum_i(0{,}64b_i^{(k)}+c_i^{(k)}+h_i)x_i\le\beta R_0}$$

A igualdade $A=B$ pertence a ambos os regimes, com a mesma oferta proteica. A união das duas regiões reproduz exatamente o mínimo no problema com coeficientes fixos.

**Por que não introduzir apenas uma variável auxiliar $z\le A,z\le B$?** Essas desigualdades, sozinhas, não asseguram $z=\min(A,B)$. Com limites inferior e superior de proteína e objetivo de custo, o LP poderia subestimar a proteína microbiana artificialmente para respeitar o limite superior. A seleção de regimes elimina essa liberdade indevida.

## 9. Combinação com os casos energéticos

A energia total admite três casos para vacas em lactação, enquanto a proteína admite dois. A combinação resulta em seis tipos de subproblema:

| Energia total | Regime TDN | Regime PDR |
|---|---|---|
| Manutenção | maintenance/tdn | maintenance/rdp |
| Lactação | lactation/tdn | lactation/rdp |
| Crescimento | growth/tdn | growth/rdp |

Para crescimento e pré-parto, a energia total não é aplicada e restam dois regimes proteicos. Cada caso pode demandar múltiplas resoluções lineares; seis casos não significam seis chamadas totais ao solver.

## 10. Implementação

`linear/nrc/protein.py` reutiliza os métodos originais de desconto, passagem, PDR e PNDR para construir quatro vetores de coeficientes (`microbial_tdn`, `microbial_rdp`, `digestible_rup`, `endogenous`).

Trecho representativo de `add_protein_constraints()`:

```python
microbial_tdn = pulp.lpDot(tdn, variables)
microbial_rdp = pulp.lpDot(rdp, variables)
digestible_rup = pulp.lpDot(rup, variables)
endogenous_protein = pulp.lpDot(endogenous, variables)

if protein_case == "tdn":
    model += (microbial_tdn <= microbial_rdp, "Microbial_TDN_Limiting")
    microbial_protein = 0.64 * microbial_tdn
else:
    model += (microbial_rdp <= microbial_tdn, "Microbial_RDP_Limiting")
    microbial_protein = 0.64 * microbial_rdp

protein_supply = microbial_protein + digestible_rup + endogenous_protein
```

Os limites de PM são adicionados à expressão linear resultante. `linear/nrc/model.py` admite receber coeficientes proteicos previamente calculados ou calculá-los a partir da referência. No fluxo completo, `_solve_nrc_case()` recalcula os coeficientes proteicos a cada iteração usando a referência atual e os fornece explicitamente ao construtor. A referência é substituída pela candidata quando o caso continua, inclusive após uma aprovação. Ver capítulo 06.

## 11. Validação e limitações

`validate_protein_constraints()` converte a dieta candidata em vetor de decisão e chama `RationOptimizer.protein_constraint_lower()` e `protein_constraint_upper()`. As margens devem ser finitas e não inferiores a $-10^{-6}$ por padrão.

Essa validação recalcula a oferta usando a dieta candidata, não os coeficientes congelados. A validade do LP não implica automaticamente validade nutricional pelas funções originais. A enumeração dos regimes é exata no LP fixado, mas o algoritmo completo continua aproximado em relação ao modelo não linear.

## 12. Referências e rastreabilidade

- `nutrition_supply_calculator.py`: `calculate_metabolizable_protein_supply`, `_calculate_percentage_of_concentrates`, `_calculate_protein_passage_rates`, `_calculate_rumen_degradable_protein_percentages`, `_calculate_rumen_undegradable_protein_percentages`.
- `ration_optimizer.py`: `_calculate_protein_constraint_parameters`, `protein_constraint_lower`, `protein_constraint_upper`.
- `linear/nrc/protein.py`, `linear/nrc/model.py`, `linear/nrc/categories.py`.
- Referências internas no código: `[AN.SUP.9]` a `[AN.SUP.14]`, `[AN.SUP.25]` a `[AN.SUP.30]`.
- NRC (2001), *Nutrient Requirements of Dairy Cattle: Seventh Revised Edition*, DOI: https://doi.org/10.17226/9825. A docstring original menciona a página 319 para proteína endógena; essa indicação ainda não foi conferida independentemente na obra.

Este documento descreve as equações da implementação enviada, não uma verificação independente de todas as fórmulas do NRC.
