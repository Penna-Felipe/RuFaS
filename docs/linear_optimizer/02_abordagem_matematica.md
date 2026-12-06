# 02 — Escolha da abordagem matemática

## Alternativas consideradas conceitualmente
| Abordagem | Vantagem | Limitação neste problema |
|---|---|---|
| NLP/SLSQP | Avalia funções originais diretamente | Resultado local e dependência da inicialização |
| LP de coeficientes fixos | Simplicidade | Coeficientes podem deixar de representar a dieta encontrada |
| Taylor de primeira ordem | Aproximação local por gradientes | Derivadas e tratamento de regimes/pontos não diferenciáveis |
| MILP por casos/funções por partes | Representa disjunções com variáveis discretas | Complexidade adicional; não elimina sozinho a dependência contínua dos coeficientes |
| LP iterativo com enumeração | Reutiliza cálculos nutricionais e mantém subproblemas contínuos | Requer validação e não garante convergência global |

A tabela é uma justificativa metodológica, não uma comparação experimental entre todas as alternativas. Somente HiGHS e SLSQP são comparados no MVP.

## Estratégia adotada
Preservar a função objetivo $c^Tx$ e os limites. Eliminar denominadores de médias ponderadas quando $D(x)>0$ (equivalência exata). Calcular coeficientes unitários de minerais com as funções originais. Para energia e proteína, fixar coeficientes na referência $r^k$:

$$E_s(x)=\sum_i e_{si}(x)x_i\quad\longrightarrow\quad \widehat E_s(x;r^k)=\sum_i e_{si}(r^k)x_i.$$

A igualdade vale na referência; fora dela trata-se de aproximação, não necessariamente uma expansão de Taylor. Para Taylor, o gradiente incluiria também a derivada dos coeficientes dependentes de $x$. O método não calcula esse gradiente.

Com os coeficientes fixados, a restrição de energia total com máximo é união de três conjuntos. A oferta de proteína microbiana com mínimo é representada em dois regimes, impondo a desigualdade que identifica o menor ramo. A enumeração evita variáveis binárias. Em lactação há seis combinações; nas demais categorias suportadas, duas. Essa decomposição é exata para a referência fixa, não torna o NLP inteiro equivalente a um LP.

## Critério de aceitação
Resolver cada LP e avaliar a dieta pelas funções originais. Uma solução validada, dentro da tolerância, é uma candidata admissível. Selecionar a candidata de menor custo dentre as encontradas. O menor custo observado não é prova de ótimo global. A atualização das referências permite reduzir discrepâncias, mas não é prova de convergência.

**Fontes:** `linear/model.py`, `linear/nrc/model.py`, `linear/nrc/energy.py`, `linear/nrc/protein.py`, `linear/nrc/categories.py`, `linear/validation.py`.
