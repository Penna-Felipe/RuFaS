# 07 — Integração e experimentos

## Integração com o simulador
`HerdManager` lê `animal.ration.optimizer_backend`, padrão `slsqp`, e propaga a escolha para `Pen`, que instancia `RationOptimizer`. O gerenciamento do rebanho, os requisitos e a produção de leite permanecem no RuFaS. A formulação ignora baias vazias, seleciona ingredientes permitidos e calcula uma dieta por baia populada. Bezerros seguem `use_user_defined_ration`; na modalidade automática, o código atribui frações iguais aos alimentos disponíveis para essa categoria. Não são um caso de otimização HiGHS versus SLSQP.

`attempt_optimization()` monta uma configuração comum e limites efetivos. O HiGHS é usado apenas se solicitado e se padrão NRC e categoria forem suportados; caso contrário, o backend efetivo é SLSQP. Isso deve ser identificado nos relatórios. Para o HiGHS, o adaptador copia os limites efetivos e converte o resultado ao formato esperado pelo RuFaS. O SLSQP continua recebendo as funções originais. As quantidades são preservadas sem arredondamento.

## Organização do código desenvolvido

`ration/otimizador_alimentar_linear.py` contém `LinearRationOptimizer`, responsável pela orquestração. Os módulos `linear/model.py`, `solver.py`, `validation.py`, `diagnostics.py`, `constraints/` e `nrc/` implementam as funções delegadas. Os arquivos `linear/optimizer.py` e `linear/results.py` estão vazios, conforme informado pelo autor; não são componentes operacionais. A conclusão dessa modularização é uma melhoria futura, não um requisito matemático.

## Dois níveis de iteração
As iterações internas do método linear atualizam referências para resolver um problema nutricional de uma tentativa. Já o laço externo da baia recalcula exigências e pode repetir formulações de lactação, inclusive com redução de leite prevista pelo RuFaS. A ampliação de DMI na lógica examinada é condicionada à dieta definida pelo usuário. Categorias sem lactação fazem uma tentativa. O limite de tentativas é verificado com `>` no código, não `>=`. Em caso de falha, a baia pode usar a dieta definida pelo usuário ou a anterior; se não houver anterior, pode lançar erro. Assim, execução concluída não equivale necessariamente a todas as dietas aprovadas.

## Indicadores
Se $x_{bti}$ representa kg MS/animal/dia para baia $b$, dia $t$, com $N_{bt}$ animais e preços $c_i$, o custo estimado agregado é

$$C=\sum_t\sum_b N_{bt}\sum_i c_i x_{bti}.$$

O custo por kg de leite é $C/L$ quando $L>0$. A produção é resultado do simulador, não variável maximizada pelo solver. A comparação deve preservar entradas, período, população inicial e semente, e utilizar dias comuns para resultados parciais.

Instrumentação com `perf_counter`: tempo de preparação = início do método menos início da tentativa; tempo do método = fim menos início do método; tempo da tentativa = soma dos dois. O tempo do método linear inclui construção de LPs e validação; não é apenas tempo interno do solver. `Pen._report_optimization_metrics()` registra dia, baia, categoria, tentativa, backend efetivo, tempos e sucesso. Separar tempos de simulação integral dos tempos de otimização. Repetir ensaios para reduzir ruído.

## Sensibilidade a preços
Para um ingrediente, alterar somente seu preço $p=p_0(1+v/100)$, executar os dois métodos independentemente e comparar cada método com seu próprio cenário de referência. Para indicador $Y$:

$$S_Y=\frac{(Y-Y_0)/Y_0}{(p-p_0)/p_0}.$$

Indefinido se $Y_0=0$ ou $p=p_0$. Não confundir com derivada local ou preço-sombra. Comparações relativas requerem períodos completos equivalentes.

## Resultado preliminar — arquivo `indicadores.csv`
Dados enviados: ingrediente 167 (farelo de soja), preço base 5, 9 cenários de -80% a +80%, um dia por cenário, 18 execuções concluídas. Recorte:

| Variação | Preço/kg MS | Custo HiGHS | Custo SLSQP |
|---:|---:|---:|---:|
| -80% | 1 | 389,3965 | 389,4231 |
| -20% | 4 | 870,8902 | 870,9100 |
| 0% | 5 | 1031,3881 | 1031,4082 |
| +20% | 6 | 1191,8860 | 1191,9062 |
| +80% | 9 | 1673,3798 | 1673,3901 |

Todas as linhas registram 3202,6889 kg de leite, consumo de soja de aproximadamente 160,4979 kg MS e aprovação de 100% (3/3 dietas por execução). A sensibilidade de custo HiGHS é aproximadamente 0,778067 fora da referência. Como a quantidade permanece estável, o custo cresce linearmente nesse intervalo. A participação da soja no custo base explica o coeficiente: $5\times160,4979/1031,3881\approx0,7781$.

No cenário base, o tempo acumulado de otimização foi 1,1685 s para HiGHS e 0,1064 s para SLSQP. Neste ensaio o HiGHS não foi mais rápido; os custos são muito próximos. Não generalizar uma amostra de um dia para desempenho ou qualidade global. Os valores vêm do CSV fornecido, não de nova simulação.

**Fontes:** `herd_manager.py`, `pen.py`, `ration_optimizer.py`, `calf_ration_manager.py`, `indicadores.csv` e implementação de análise de sensibilidade discutida anteriormente.
