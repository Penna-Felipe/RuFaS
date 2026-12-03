import sys
from pathlib import Path

import streamlit as st

from interface.telas.resultados import (
    exibir_resultados,
)

from interface.telas.alimentos import (
    exibir_alimentos,
)


# Identifica a pasta raiz do projeto.
RAIZ_PROJETO = Path(__file__).resolve().parents[1]

# Permite importar os módulos da pasta experimentos.
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))


from experimentos.executar_simulacao import (
    executar_experimento,
)

from experimentos.comparar_otimizadores import (
    comparar_simulacoes,
)


# Configura as propriedades gerais da página.
st.set_page_config(
    page_title="RuFaS - Dairy Optimization",
    page_icon="🐄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializa o armazenamento da sessão.
if "resultados" not in st.session_state:
    st.session_state["resultados"] = None

if "comparacoes" not in st.session_state:
    st.session_state["comparacoes"] = None

if "dias_simulados" not in st.session_state:
    st.session_state["dias_simulados"] = None

# Menu lateral da aplicação.
st.sidebar.title("RuFaS")

st.sidebar.caption(
    "Simulação e otimização nutricional"
)

pagina = st.sidebar.radio(
    "Navegação",
    [
        "Início",
        "Simulação",
        "Alimentos",
        "Resultados",
        "Análise de sensibilidade",
        "Estoque",
    ],
)


# Página inicial.
if pagina == "Início":

    st.title("RuFaS - Dairy Optimization")

    st.subheader(
        "Simulação e otimização de dietas bovinas"
    )

    st.write(
        "Plataforma de análise nutricional e econômica "
        "baseada no Ruminant Farm Systems Model."
    )

    st.info(
        "Utilize o menu lateral para navegar "
        "entre as funcionalidades."
    )


# Página de configuração da simulação.
elif pagina == "Simulação":

    st.title("Configuração da simulação")

    dias = st.number_input(
        "Quantidade de dias",
        min_value=1,
        max_value=365,
        value=3,
        step=1,
    )

    st.write("Padrão nutricional: NRC")

    st.write("Métodos de otimização: HiGHS e SLSQP")

    executar = st.button(
        "Executar simulação",
        type="primary",
    )

    if executar:

        try:

            with st.spinner(
                "Executando simulações HiGHS e SLSQP..."
            ):

                # Executa os dois métodos.
                resultados = executar_experimento(
                    int(dias)
                )

                # Recupera os resultados individuais.
                highs = resultados["highs"]["simulacao"]
                slsqp = resultados["slsqp"]["simulacao"]

                # Gera as comparações.
                comparacoes = comparar_simulacoes(
                    highs,
                    slsqp,
                )

                # Armazena os resultados na sessão.
                st.session_state["resultados"] = resultados

                st.session_state["comparacoes"] = comparacoes

                st.session_state["dias_simulados"] = int(dias)

            st.success(
                "Simulação concluída com sucesso!"
            )

            st.info(
                "Acesse a página Resultados "
                "para visualizar as comparações."
            )

        except Exception as erro:

            st.error(
                "Ocorreu um erro durante a simulação."
            )

            st.exception(erro)

elif pagina == "Resultados":

    exibir_resultados()

elif pagina == "Alimentos":

    exibir_alimentos()

# Demais páginas, que serão implementadas posteriormente.
else:

    st.title(pagina)

    st.info("Funcionalidade em desenvolvimento.")