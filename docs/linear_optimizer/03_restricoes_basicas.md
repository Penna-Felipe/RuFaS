# 03 — Restrições básicas da formulação de dietas

## 1. Notação e domínio

Seja $I=\{1,\ldots,n\}$ o conjunto de ingredientes disponíveis para uma baia. A variável contínua $x_i$ representa kg de matéria seca (MS) do ingrediente $i$ por animal por dia. Definimos:

$$D(x)=\sum_{i\in I}x_i,\qquad 0\le l_i\le x_i\le u_i.$$

Os limites efetivos são provenientes de `RationOptimizer._build_bounds()` ou da rotina de limites para dietas definidas pelo usuário. O modelo de custo utiliza preços constantes $c_i$ por kg de MS:

$$\min Z(x)=\sum_i c_ix_i.$$

A função objetivo e os limites já são lineares. Não se realiza aproximação. Para as restrições de concentração, assume-se $D(x)>0$. O RuFaS rejeita a dieta de consumo nulo nas funções fracionárias; a equivalência algébrica abaixo não vale nesse ponto. Um limite inferior de consumo estritamente positivo assegura esse domínio.

## 2. Consumo de matéria seca (DMI)

A matéria seca total deve atender a uma faixa em torno das exigências calculadas pelo RuFaS. Sejam $D_a$ a exigência atual, $D_0$ a exigência inicial e $\alpha$ a tolerância efetiva da configuração.

### Formulação original

`DMI_constraint_lower()` e `DMI_constraint_upper()` retornam margens:

$$g_1(x)=D(x)-D_a(1-\alpha)\ge0,$$
$$g_2(x)=D_0(1+\alpha)-D(x)\ge0.$$

### Formulação linear

Isolando a soma das quantidades:

$$\boxed{\sum_i x_i\ge D_a(1-\alpha)}$$
$$\boxed{\sum_i x_i\le D_0(1+\alpha)}$$

Não há aproximação. Preserva-se a distinção entre exigências inicial e atual, que podem diferir durante as tentativas de reformulação. O valor padrão de $\alpha$ é 0,30; `RationManager.effective_dmi_constraint_fraction()` determina o valor efetivo, inclusive zero em configurações com consumo informado.

### Implementação

`linear/constraints/dry_matter.py`, função `add_dmi_constraints()`:

```python
total_dmi = pulp.lpSum(variables)
minimum_dmi = current_dmi * (1 - tolerance)
maximum_dmi = initial_dmi * (1 + tolerance)
model += (total_dmi >= minimum_dmi, "DMI_Minimum")
model += (total_dmi <= maximum_dmi, "DMI_Maximum")
```

## 3. Fibra em detergente neutro (FDN)

Seja $f_i$ a concentração de FDN do ingrediente em percentual da MS (por exemplo, 40 para 40%). Os limites do RuFaS são $F_{\min}=25$ e $F_{\max}=45$.

### Equações originais

$$\frac{\sum_i f_ix_i}{D(x)}-F_{\min}\ge0,$$
$$F_{\max}-\frac{\sum_i f_ix_i}{D(x)}\ge0.$$

### Desenvolvimento algébrico

Como $D(x)>0$, multiplicar ambos os lados da primeira desigualdade por $D(x)$ preserva seu sentido:

$$\sum_i f_ix_i\ge F_{\min}D(x)
=F_{\min}\sum_i x_i.$$

Subtraindo o lado direito:

$$\boxed{\sum_i(f_i-F_{\min})x_i\ge0}.$$

De modo análogo, a segunda desigualdade resulta em:

$$\sum_i f_ix_i\le F_{\max}\sum_i x_i,$$
$$\boxed{\sum_i(f_i-F_{\max})x_i\le0}.$$

A transformação é exata para consumo positivo. Não utiliza Taylor nem atualização iterativa de coeficientes.

### Implementação

`linear/constraints/fiber.py`, `add_ndf_constraints()`:

```python
weighted_ndf = pulp.lpSum(
    ration_config.NDF_list[i] * variables[i]
    for i in range(len(variables))
)
model += (weighted_ndf >= minimum_ndf * total_dmi, "NDF_Minimum")
model += (weighted_ndf <= maximum_ndf * total_dmi, "NDF_Maximum")
```

## 4. FDN proveniente de forragens

Defina $h_i=1$ quando `feed_type == FeedComponentType.FORAGE`, e $h_i=0$ nos demais casos. A função original `calculate_forage_neutral_detergent_fiber_content()` calcula a massa de FDN de forragens em kg:

$$Q_F(x)=\sum_i h_i\frac{f_i}{100}x_i.$$

O otimizador original converte a razão em percentual e exige o mínimo $F_F=15$:

$$100\frac{Q_F(x)}{D(x)}-F_F\ge0.$$

Substituindo $Q_F$:

$$\frac{\sum_i h_if_ix_i}{D(x)}\ge F_F.$$

Multiplicando por $D(x)>0$:

$$\boxed{\sum_i(h_if_i-F_F)x_i\ge0}.$$

O denominador é a MS **de toda a dieta**, não somente das forragens. A classificação dos ingredientes é fixa em cada problema.

### Implementação

`linear/constraints/fiber.py`, `add_forage_ndf_constraint()`:

```python
forage_ndf = pulp.lpSum(
    feed.NDF * variables[i]
    for i, feed in enumerate(ration_config.feeds_used)
    if feed.feed_type == FeedComponentType.FORAGE
)
model += (
    forage_ndf >= minimum_forage_ndf * total_dmi,
    "Forage_NDF_Minimum",
)
```

## 5. Gordura máxima

Seja $e_i$ o percentual de extrato etéreo (`EE`) de cada ingrediente. O RuFaS estabelece $E_{\max}=7$.

### Equação original e reformulação

$$E_{\max}-\frac{\sum_i e_ix_i}{D(x)}\ge0.$$

Para $D(x)>0$:

$$\sum_i e_ix_i\le E_{\max}D(x),$$
$$\boxed{\sum_i(e_i-E_{\max})x_i\le0}.$$

A transformação é exata, com coeficientes fixos.

### Implementação

`linear/constraints/fat.py`, `add_fat_constraint()`:

```python
weighted_fat = pulp.lpSum(
    ration_config.EE_list[i] * variables[i]
    for i in range(len(variables))
)
model += (weighted_fat <= maximum_fat * total_dmi, "Fat_Maximum")
```

## 6. Cálcio e fósforo

As funções originais `calculate_calcium_supply()` e `calculate_phosphorus_supply()` calculam a oferta digestível em gramas por animal por dia. Sejam $a_i$ e $p_i$ os percentuais de cálcio e fósforo na MS e $d_{Ca,i}$ e $d_{P,i}$ os fatores de digestibilidade.

| Tipo de ingrediente | $d_{Ca,i}$ | $d_{P,i}$ |
|---|---:|---:|
| Forragem | 0,30 | 0,64 |
| Concentrado | 0,60 | 0,70 |
| Mineral | 0,95 | 0,80 |
| Outro | 0,00 | 0,00 |

Esses são os valores implementados no calculador do RuFaS.

### Cálcio — equação original

$$Ca(x)=1000\sum_i x_i\frac{a_i}{100}d_{Ca,i}.$$

A divisão por 100 converte percentual em fração; a multiplicação por 1000 converte kg em g. A exigência $R_{Ca}$ é fornecida pelo calculador nutricional.

$$Ca(x)-R_{Ca}\ge0.$$

Definindo o coeficiente unitário $A_i=10a_id_{Ca,i}$ em g/kg MS:

$$\boxed{\sum_i A_ix_i\ge R_{Ca}}.$$

### Fósforo — equação original

$$P(x)=1000\sum_i x_i\frac{p_i}{100}d_{P,i}.$$

O RuFaS considera o maior valor entre a exigência nutricional e a exigência baseada em processos:

$$R_P=\max(R_{P,\text{nutricional}},R_{P,\text{processo}}).$$

Como ambas são parâmetros fixos da tentativa, esse máximo não introduz não linearidade nas variáveis de decisão.

Definindo $B_i=10p_id_{P,i}$:

$$\boxed{\sum_i B_ix_i\ge R_P}.$$

### Exemplo de unidade

Um concentrado contendo 0,5% de cálcio com digestibilidade 0,60 fornece $10(0,5)(0,60)=3$ g de cálcio digestível por kg MS. Se utilizado em 2 kg MS, fornece 6 g. Exemplo ilustrativo.

### Implementação

Em vez de duplicar os fatores de digestibilidade, `linear/constraints/minerals.py` reutiliza as funções originais com `FeedInRation(amount=1.0, info=feed)`. O resultado é o coeficiente unitário em g/kg MS. A oferta total é obtida pelo produto escalar das quantidades e dos coeficientes.

```python
unit_feed = FeedInRation(amount=1.0, info=feed)
calcium_supply = NutritionSupplyCalculator.calculate_calcium_supply([unit_feed])
phosphorus_supply = NutritionSupplyCalculator.calculate_phosphorus_supply([unit_feed])
```

Os coeficientes são exatos porque os calculadores são aditivos e os fatores não dependem da composição da dieta.

## 7. Síntese

As oito restrições básicas são: duas de consumo, duas de FDN, uma de FDN de forragens, uma de gordura, uma de cálcio e uma de fósforo. Juntamente com a função objetivo e os limites, formam a base linear utilizada pelo modelo NRC. Não requerem aproximação iterativa.

## 8. Rastreabilidade

- `ration_optimizer.py`: métodos `objective`, `_build_bounds`, `DMI_constraint_lower`, `DMI_constraint_upper`, `NDF_constraint_lower`, `NDF_constraint_upper`, `forage_NDF_constraint`, `fat_constraint`, `calcium_constraint`, `phosphorus_constraint`.
- `nutrition_supply_calculator.py`: métodos de oferta de cálcio, fósforo e FDN de forragens.
- `animal_module_constants.py`: limites e fatores do RuFaS.
- `linear/constraints/{dry_matter,fiber,fat,minerals}.py`: implementação linear.

Referência nutricional citada no calculador original: National Research Council. *Nutrient Requirements of Dairy Cattle: Seventh Revised Edition*. 2001. DOI: https://doi.org/10.17226/9825. Os limites operacionais acima são registrados como parâmetros da implementação RuFaS; a correspondência com páginas e equações da obra deve ser conferida antes da publicação acadêmica.
