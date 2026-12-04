import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from interface.telas.resultados import (
    exibir_resultados,
)

from interface.telas.alimentos import (
    exibir_alimentos,
)

from interface.telas.simulacao import (
    exibir_validacao_simulacao,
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
    key="pagina_navegacao",
)

# Inicializa o controle de navegação.
if "pagina_anterior" not in st.session_state:

    st.session_state["pagina_anterior"] = pagina

# Verifica se o usuário mudou de página.
if st.session_state["pagina_anterior"] != pagina:

    # Retorna a rolagem para o início da página.
    components.html(
        """
        <script>
            setTimeout(function() {

                const principal =
                    window.parent.document.querySelector(
                        '[data-testid="stMain"]'
                    );

                if (principal) {
                    principal.scrollTo(0, 0);
                }

                window.parent.scrollTo(0, 0);

            }, 100);
        </script>
        """,
        height=0,
        width=0,
    )

    # Atualiza a última página acessada.
    st.session_state["pagina_anterior"] = pagina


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

    st.divider()

    # Valida a configuração alimentar.
    simulacao_autorizada = (
        exibir_validacao_simulacao()
    )

    configuracao_alimentos = st.session_state[
        "configuracao_alimentos"
    ]

    st.info(
        f"A simulação utilizará os "
        f"{len(configuracao_alimentos['feeds'])} "
        "alimentos configurados na propriedade, "
        "com seus respectivos preços e "
        "ingredientes permitidos por categoria animal."
    )

    st.caption(
        "Nesta versão, as quantidades em estoque "
        "ainda não influenciam a otimização."
    )

    st.divider()

    # Reserva um espaço para o botão.
    espaco_botao = st.empty()

    executar = espaco_botao.button(
        "Executar simulação",
        type="primary",
        disabled=not simulacao_autorizada,
        key="executar_simulacao",
    )

    # Executa somente se a configuração estiver autorizada.
    if executar and simulacao_autorizada:

        # Substitui o botão original por um bloqueado.
        espaco_botao.button(
            "Simulação em andamento...",
            disabled=True,
            key="simulacao_em_andamento",
        )

        # Cria o painel de acompanhamento.
        status = st.status(
            "Executando simulação...",
            expanded=True,
        )

        try:

            status.write(
                "Configuração alimentar validada."
            )

            status.write(
                f"Preparando simulação de {int(dias)} dias."
            )

            status.write(
                "Executando os otimizadores HiGHS e SLSQP."
            )

            # Executa os dois métodos.
            resultados = executar_experimento(
                dias=int(dias),
                configuracao_alimentos=(
                    configuracao_alimentos
                ),
            )

            status.write(
                "Execução dos otimizadores concluída."
            )

            # Recupera os resultados individuais.
            highs = resultados["highs"]["simulacao"]

            slsqp = resultados["slsqp"]["simulacao"]

            status.write(
                "Comparando os resultados obtidos."
            )

            # Gera as comparações.
            comparacoes = comparar_simulacoes(
                highs,
                slsqp,
            )

            # Armazena os resultados na sessão.
            st.session_state["resultados"] = resultados

            st.session_state["comparacoes"] = comparacoes

            st.session_state["dias_simulados"] = int(dias)

            status.write(
                "Resultados armazenados com sucesso."
            )

            # Atualiza o painel para concluído.
            status.update(
                label="Simulação concluída com sucesso!",
                state="complete",
                expanded=True,
            )

        except Exception as erro:

            # Atualiza o painel para indicar falha.
            status.update(
                label="Falha durante a simulação.",
                state="error",
                expanded=True,
            )

            st.error(
                "Ocorreu um erro durante a simulação."
            )

            st.exception(erro)

        finally:

            # Libera o espaço do botão bloqueado.
            espaco_botao.empty()

            espaco_botao.button(
                "Configurar nova simulação",
                key="nova_simulacao",
                on_click=lambda: None,
            )

    # Disponibiliza os últimos resultados concluídos.
    if st.session_state.get("comparacoes") is not None:

        st.divider()

        st.caption(
            "Resultados da última simulação "
            "concluída disponíveis."
        )

        st.write(
            f"Dias simulados: "
            f"{st.session_state['dias_simulados']}"
        )

        # Navegação para a página de resultados.
        def ir_para_resultados():

            st.session_state["pagina_navegacao"] = (
                "Resultados"
            )

        st.button(
            "Visualizar resultados →",
            type="primary",
            on_click=ir_para_resultados,
            key="botao_resultados_simulacao",
        )

elif pagina == "Resultados":

    exibir_resultados()

elif pagina == "Alimentos":

    exibir_alimentos()

# Demais páginas, que serão implementadas posteriormente.
else:

    st.title(pagina)

    st.info("Funcionalidade em desenvolvimento.")