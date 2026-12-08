# Otimização de dietas bovinas integrada ao RuFaS

## 1. Objetivo

Investigar uma alternativa à programação não linear empregada pelo RuFaS na formulação de dietas, utilizando problemas lineares sucessivos resolvidos com HiGHS, construídos em PuLP, com validação pelas equações nutricionais originais.

O objetivo econômico permanece a minimização do custo alimentar, respeitando as exigências nutricionais dos animais.

## 2. Escopo

O projeto encontra-se em estágio de MVP, contemplando:

- Simulação em modo `animals_only`.
- Padrão nutricional NRC.
- Alimentos adquiridos por compra.
- Formulação de dietas por baia.
- Otimização linear iterativa com HiGHS.
- Comparação com o método original SLSQP.
- Validação pelas equações nutricionais originais do RuFaS.
- Interface web desenvolvida em Streamlit.
- Análise de sensibilidade ao preço dos ingredientes.
- Comparação de resultados econômicos, nutricionais e computacionais.

Bezerros seguem o tratamento nutricional específico do RuFaS.

A implementação linear do padrão NASEM, o gerenciamento de estoque e a substituição controlada de ingredientes são considerados trabalhos futuros.

## 3. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python 3.12.10 | Linguagem de desenvolvimento |
| RuFaS | Simulação de sistemas de produção leiteira |
| PuLP | Modelagem dos problemas lineares |
| HiGHS | Resolução dos problemas lineares |
| SciPy / SLSQP | Otimização não linear original |
| NumPy | Operações numéricas |
| Pandas | Processamento de resultados |
| Streamlit | Interface web |
| Git | Controle de versão |

## 4. Instalação e configuração do ambiente

### 4.1. Pré-requisitos

Antes de iniciar, certifique-se de possuir:

- Python 3.12.10, versão utilizada no desenvolvimento.
- Git.
- Terminal PowerShell ou equivalente.

Links para instalação:

- [Python 3.12.10](https://www.python.org/downloads/release/python-31210/)
- [Git](https://git-scm.com/downloads)

### 4.2. Clonar o repositório

```powershell
git clone -b feature/web-application https://github.com/Penna-Felipe/RuFaS.git
```

Acesse a pasta do projeto:

```powershell
cd RuFaS
```

Todos os comandos seguintes devem ser executados a partir da pasta raiz do repositório.

### 4.3. Verificar a versão do Python

```powershell
py -3.12 --version
```

Versão utilizada durante o desenvolvimento:

```text
Python 3.12.10
```

### 4.4. Criar o ambiente virtual

Crie um ambiente virtual para isolar as dependências do projeto.

```powershell
py -3.12 -m venv .venv
```

### 4.5. Ativar o ambiente virtual

No Windows, utilizando PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Caso o PowerShell bloqueie a execução do script de ativação, execute:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Em seguida, tente ativar novamente:

```powershell
.\.venv\Scripts\Activate.ps1
```

A alteração da política de execução é válida somente para a sessão atual do PowerShell.

No Linux ou macOS:

```bash
source .venv/bin/activate
```

No Linux ou macOS, o ambiente deve ser previamente criado com `python3.12 -m venv .venv`.

Após a ativação, o terminal deverá apresentar o prefixo `(.venv)`.

### 4.6. Instalar as dependências

Atualize o gerenciador de pacotes:

```powershell
python -m pip install --upgrade pip
```

Instale as dependências utilizadas no desenvolvimento:

```powershell
python -m pip install -r requirements_completo.txt
```

O arquivo `requirements_completo.txt` contém as dependências registradas no ambiente de desenvolvimento, incluindo as bibliotecas necessárias para simulação, otimização e interface web.

### 4.7. Verificar a instalação

Verifique se existem conflitos entre as dependências:

```powershell
python -m pip check
```

Resultado esperado:

```text
No broken requirements found.
```

Verifique a disponibilidade dos solvers:

```powershell
python -c "import pulp; print(pulp.listSolvers(onlyAvailable=True))"
```

O solver `HiGHS` deve estar presente na lista retornada.

Verifique também a instalação do Streamlit:

```powershell
python -m streamlit --version
```

## 5. Executar a aplicação web

Com o ambiente virtual ativado e as dependências instaladas, execute:

```powershell
python -m streamlit run interface/app.py
```

A aplicação deverá ser disponibilizada no navegador.

Endereço local padrão:

```text
http://localhost:8501
```

Para encerrar a aplicação, utilize `Ctrl + C` no terminal.

Para desativar o ambiente virtual:

```powershell
deactivate
```

### 5.1. Executar novamente a aplicação

Após a primeira instalação, não é necessário recriar o ambiente virtual ou reinstalar todas as dependências.

Basta acessar a pasta raiz do projeto e executar:

```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run interface/app.py
```

## 6. Funcionamento da aplicação

A aplicação permite realizar as seguintes etapas:

### 6.1. Configuração dos alimentos

- Consultar a biblioteca nutricional de alimentos.
- Selecionar os ingredientes disponíveis.
- Definir os preços dos ingredientes.
- Configurar os alimentos utilizados pelas categorias animais.

### 6.2. Configuração da simulação

- Definir o período de simulação.
- Configurar o cenário experimental.
- Executar a comparação entre HiGHS e SLSQP.

### 6.3. Análise dos resultados

- Comparar as dietas formuladas.
- Avaliar as exigências e ofertas nutricionais.
- Comparar os custos alimentares.
- Analisar a produção de leite.
- Verificar a aprovação nutricional.
- Comparar os tempos computacionais.

### 6.4. Análise de sensibilidade

- Selecionar um ingrediente.
- Definir uma faixa de variação de preço.
- Gerar diferentes cenários econômicos.
- Executar os dois métodos de otimização.
- Avaliar os efeitos sobre os custos, a composição das dietas e os resultados da simulação.

## 7. Arquitetura simplificada

```mermaid
flowchart TD
    A[Interface Streamlit] --> B[Configuração dos alimentos e da simulação]
    B --> C[Executor de experimentos]
    C --> D[RuFaS]
    D --> E[RationOptimizer]
    E --> F[HiGHS - Método linear iterativo]
    E --> G[SLSQP - Método não linear]
    F --> H[Resultados da otimização]
    G --> H
    H --> I[Continuidade da simulação]
    I --> J[Extração e comparação dos resultados]
    J --> K[Interface de resultados]
```

## 8. Metodologia matemática

A abordagem implementada utiliza três estratégias principais:

- Preservação das restrições originalmente lineares.
- Reformulação algébrica exata das restrições que permitem essa transformação.
- Aproximação iterativa das restrições energéticas e proteicas por meio da fixação temporária dos coeficientes nutricionais.

A função objetivo original é preservada.

Cada subproblema linear é resolvido pelo HiGHS, e as dietas candidatas são avaliadas utilizando as restrições nutricionais originais do RuFaS.

A solução selecionada corresponde à dieta validada de menor custo encontrada durante o processo iterativo, sem garantia de ótimo global do problema não linear original.

## 9. Roteiro de leitura

A documentação matemática e computacional encontra-se organizada nos seguintes capítulos:

| Documento | Conteúdo |
|---|---|
| [01 — Modelo original](01_modelo_original.md) | Formulação original do RuFaS |
| [02 — Abordagem matemática](02_abordagem_matematica.md) | Metodologia e justificativas |
| [03 — Restrições básicas](03_restricoes_basicas.md) | Matéria seca, fibras, gordura e minerais |
| [04 — Energia](04_restricoes_energeticas.md) | Equações energéticas e aproximações |
| [05 — Proteína](05_restricoes_proteicas.md) | Equações proteicas e decomposição em regimes |
| [06 — Algoritmo iterativo](06_algoritmo_iterativo.md) | Resolução, validação e refinamento |
| [07 — Integração e experimentos](07_integracao_e_experimentos.md) | Arquitetura e avaliação experimental |
| [08 — Limitações e trabalhos futuros](08_limitacoes_e_trabalhos_futuros.md) | Limitações e perspectivas de desenvolvimento |

## 10. Estado atual do projeto

O projeto encontra-se em estágio de MVP funcional, destinado à avaliação preliminar da metodologia proposta.

Funcionalidades implementadas:

- [x] Estudo do modelo matemático original.
- [x] Reformulação das restrições nutricionais.
- [x] Implementação do otimizador linear iterativo.
- [x] Integração com o RuFaS.
- [x] Validação nutricional das dietas.
- [x] Comparação entre HiGHS e SLSQP.
- [x] Interface web.
- [x] Análise de sensibilidade econômica.
- [x] Documentação matemática e computacional.

Trabalhos futuros:

- [ ] Ampliação dos experimentos comparativos.
- [ ] Aprimoramento do algoritmo iterativo.
- [ ] Investigação de critérios formais de convergência.
- [ ] Implementação de restrições de estoque.
- [ ] Substituição controlada de ingredientes.
- [ ] Extensão para o padrão nutricional NASEM.
- [ ] Avaliação do consumo de CPU e memória.
- [ ] Validação científica abrangente.

## 11. Referências

- [RuFaS — Repositório original](https://github.com/RuminantFarmSystems/RuFaS)
- [NRC 2001 — Nutrient Requirements of Dairy Cattle](https://doi.org/10.17226/9825)
- [HiGHS — Linear Optimization Software](https://highs.dev/)
- [PuLP — Documentação](https://coin-or.github.io/pulp/)
- [SciPy — Documentação](https://docs.scipy.org/)
- [Streamlit — Documentação](https://docs.streamlit.io/)
