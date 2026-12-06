# 08 — Limitações e trabalhos futuros

## Limitações matemáticas
- A aproximação por coeficientes fixados é local em relação à referência; a enumeração é exata apenas com esses coeficientes fixos.
- Não há prova de convergência, estacionariedade ou ótimo global do NLP. Falha de subproblema não prova inviabilidade global.
- A aprovação verifica as restrições implementadas e tolerâncias numéricas; não representa validação clínica de dietas.
- A formulação por médias da baia não garante atendimento individual a todos os animais.
- As exigências podem mudar entre tentativas. Redução de leite e reutilização de dietas anteriores precisam ser contabilizadas na comparação.
- O avaliador nutricional e o otimizador não são idênticos em todas as regras: por exemplo, o limite proteico superior no avaliador usa a exigência atual e no otimizador usa a inicial. Documentar os critérios separadamente.

## Limitações experimentais
O conjunto atual de resultados é preliminar. São necessários mais períodos, composições, sementes e repetições, com registro de falhas, dias completos, backend efetivo, versão do código, dependências e equipamento. Tempo de método inclui tarefas além do solver. A interface é MVP acadêmico, não sistema de recomendação comercial validado.

## Trabalhos futuros
| Tema | Desenvolvimento proposto |
|---|---|
| Substituição de alimentos | Remover/adicionar alternativas por categoria; reformular a dieta |
| Limites de inclusão | Cenários graduais, com limites equivalentes para ambos os métodos |
| Estoque e compra | Restrições intertemporais de disponibilidade, demanda por baia e integração com feed manager |
| NASEM | Investigar equações de energia, digestibilidade e validação próprias |
| Inviabilidade | Distinguir falhas do LP, aproximação, limites e infeasibilidade certificada quando possível |
| Convergência | Avaliar amortecimento, regiões de confiança, múltiplas referências e critérios de parada |
| Meta produtiva | Avaliar cenários de exigência e efeitos do simulador; não assumir que excedente nutricional aumenta leite |
| Economia | Investigar receita, margem e objetivos múltiplos |
| Modularização | Separar a orquestração e estruturas de resultados, caso necessário, sem alterar a metodologia |
| Reprodutibilidade | Congelar configuração, commit, versões, sementes e exportações |

## Referência nutricional de partida
National Research Council. *Nutrient Requirements of Dairy Cattle: Seventh Revised Edition, 2001*. Washington, DC: National Academies Press. DOI: 10.17226/9825 (conforme referência no código RuFaS). As constantes e decisões de implementação do RuFaS não devem ser automaticamente atribuídas ao NRC. Conferir a documentação científica original em `docs/scientific` e os identificadores `AN.SUP` e `AN.NRC` antes da versão acadêmica final.
