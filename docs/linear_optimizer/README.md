# Otimização de dietas bovinas integrada ao RuFaS

## Objetivo
Investigar uma alternativa à programação não linear empregada pelo RuFaS na formulação de dietas: problemas lineares sucessivos resolvidos com HiGHS, construídos em PuLP, com validação pelas equações nutricionais originais. O objetivo econômico permanece a minimização do custo alimentar.

## Escopo
MVP em modo `animals_only`, padrão NRC, alimentos adquiridos por compra, formulação por baia e comparação com SLSQP. A interface Streamlit permite selecionar ingredientes, preços, categorias e duração, comparar resultados e estudar a sensibilidade a preços. Bezerros seguem o tratamento específico do RuFaS. NASEM linear, estoque e substituição controlada são trabalhos futuros.

## Roteiro de leitura
- [01 — Modelo original](01_modelo_original.md)
- [02 — Abordagem matemática](02_abordagem_matematica.md)
- [03 — Restrições básicas](03_restricoes_basicas.md)
- [04 — Energia](04_restricoes_energeticas.md)
- [05 — Proteína](05_restricoes_proteicas.md)
- [06 — Algoritmo iterativo](06_algoritmo_iterativo.md)
- [07 — Integração e experimentos](07_integracao_e_experimentos.md)
- [08 — Limitações e trabalhos futuros](08_limitacoes_e_trabalhos_futuros.md)

## Estado e rastreabilidade
Documentação para apresentação preliminar, baseada nos arquivos enviados. O capítulo 06 foi atualizado com a versão fornecida de `otimizador_alimentar_linear.py`, incluindo os critérios reais de parada, refinamento e contabilização dos LPs. Registrar o hash do commit e versões de dependências antes da avaliação definitiva. As referências NRC são as citadas no código RuFaS, ainda sem conferência bibliográfica independente de cada página/equação.
