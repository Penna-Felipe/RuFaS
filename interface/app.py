import sys
from pathlib import Path

# Identifica a pasta raiz do projeto.
RAIZ_PROJETO = Path(__file__).resolve().parents[1]

# Permite importar os módulos da pasta experimentos.
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

import streamlit as st
import streamlit.components.v1 as components

from interface.telas.sensibilidade import (
    exibir_sensibilidade,
)

from interface.servicos.alimentos import (
    carregar_configuracao_alimentos,
)

from interface.telas.resultados import (
    exibir_resultados,
)

from interface.telas.alimentos import (
    exibir_alimentos,
)

from interface.telas.simulacao import (
    exibir_validacao_simulacao,
    exibir_estados_simulacao,
)

from experimentos.executar_simulacao import (
    executar_experimento,
)

from experimentos.comparar_otimizadores import (
    comparar_simulacoes,
    obter_dias_comuns,
)


# Configura as propriedades gerais da página.
st.set_page_config(
    page_title="RuFaS - Dairy Optimization",
    page_icon="🐄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializa a configuração alimentar da aplicação.
if "configuracao_alimentos" not in st.session_state:

    st.session_state["configuracao_alimentos"] = (
        carregar_configuracao_alimentos()
    )
    
if "resultados" not in st.session_state:
    st.session_state["resultados"] = None

if "comparacoes" not in st.session_state:
    st.session_state["comparacoes"] = None

if "dias_simulados" not in st.session_state:
    st.session_state["dias_simulados"] = None

if "dias_solicitados" not in st.session_state:
    st.session_state["dias_solicitados"] = None

if "erro_comparacao" not in st.session_state:
    st.session_state["erro_comparacao"] = None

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

    st.caption(
        "Configure os parâmetros do experimento "
        "e valide a configuração alimentar."
    )

    # Divide a configuração em duas colunas.
    coluna_config, coluna_validacao = st.columns(2)

    # COLUNA ESQUERDA: parâmetros da simulação.
    with coluna_config:

        with st.container(border=True):

            st.subheader("Parâmetros da simulação")

            dias = st.number_input(
                "Quantidade de dias",
                min_value=1,
                max_value=365,
                value=3,
                step=1,
            )

            st.divider()

            st.caption("Padrão nutricional")

            st.markdown("**NRC**")

            st.caption("Métodos de otimização")

            st.markdown(
                "**:blue[HiGHS] e :orange[SLSQP]**"
            )

    # COLUNA DIREITA: validação alimentar.
    with coluna_validacao:

        with st.container(border=True):

            simulacao_autorizada = (
                exibir_validacao_simulacao()
            )

            configuracao_alimentos = st.session_state[
                "configuracao_alimentos"
            ]

            st.metric(
                "Alimentos configurados",
                len(configuracao_alimentos["feeds"]),
            )

            st.caption(
                "A simulação utilizará os preços e "
                "ingredientes permitidos por categoria animal."
            )

            st.caption(
                "O estoque ainda não influencia a otimização."
            )

    st.divider()

    st.subheader("Execução da simulação")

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

        # Cria a barra de progresso.
        barra_progresso = st.progress(
            0,
            text="Preparando simulação...",
        )

        # Cria o painel de acompanhamento.
        status = st.status(
            "Executando simulação...",
            expanded=True,
        )

        # Recebe as notificações enviadas pelo backend.
        def atualizar_progresso(
            mensagem: str,
            progresso: int,
        ) -> None:

            # Atualiza a barra de progresso.
            barra_progresso.progress(
                progresso,
                text=f"{progresso}% — {mensagem}",
            )

        try:

            status.write(
                "Configuração alimentar validada."
            )

            # Limpa os resultados da execução anterior.
            st.session_state["resultados"] = None
            st.session_state["comparacoes"] = None
            st.session_state["dias_simulados"] = None
            st.session_state["dias_solicitados"] = int(dias)
            st.session_state["erro_comparacao"] = None

            # Executa os dois métodos.
            resultados = executar_experimento(
                dias=int(dias),
                configuracao_alimentos=(
                    configuracao_alimentos
                ),
                callback_progresso=atualizar_progresso,
            )

            # Preserva os resultados individuais antes
            # de tentar realizar qualquer comparação.
            st.session_state["resultados"] = resultados

            highs = resultados["highs"]["simulacao"]

            slsqp = resultados["slsqp"]["simulacao"]

            comparacoes = None

            # Verifica se os dois métodos possuem
            # resultados disponíveis para comparação.
            if (
                resultados["highs"]["estado"]
                in ("concluida", "parcial")
                and resultados["slsqp"]["estado"]
                in ("concluida", "parcial")
                and highs is not None
                and slsqp is not None
            ):

                try:

                    dias_comuns = obter_dias_comuns(
                        highs,
                        slsqp,
                    )

                    if dias_comuns:

                        atualizar_progresso(
                            f"Comparando {len(dias_comuns)} "
                            "dia(s) em comum.",
                            97,
                        )

                        comparacoes = comparar_simulacoes(
                            highs,
                            slsqp,
                        )

                        st.session_state["comparacoes"] = (
                            comparacoes
                        )

                        st.session_state["dias_simulados"] = (
                            len(dias_comuns)
                        )

                    else:

                        st.session_state["erro_comparacao"] = (
                            "Não existem dias em comum "
                            "entre os métodos."
                        )

                except Exception as erro:

                    # Uma falha na comparação não elimina
                    # os resultados individuais.
                    st.session_state["erro_comparacao"] = (
                        f"{type(erro).__name__}: {erro}"
                    )

            else:

                st.session_state["erro_comparacao"] = (
                    "Um ou ambos os métodos não possuem "
                    "resultados válidos para comparação."
                )

            # Identifica o estado geral do experimento.
            simulacao_completa = all(
                resultado["estado"] == "concluida"
                for resultado in resultados.values()
            )

            atualizar_progresso(
                "Processamento do experimento finalizado.",
                100,
            )

            # Atualiza o painel conforme o resultado.
            if comparacoes is not None:

                if simulacao_completa:

                    status.update(
                        label="Simulação concluída com sucesso!",
                        state="complete",
                        expanded=True,
                    )

                else:

                    status.update(
                        label="Simulação finalizada parcialmente.",
                        state="complete",
                        expanded=True,
                    )

                    status.warning(
                        "A comparação utiliza somente "
                        "os dias disponíveis nos dois métodos."
                    )

            else:

                status.update(
                    label="Execução finalizada sem comparação.",
                    state="error",
                    expanded=True,
                )

                status.warning(
                    st.session_state["erro_comparacao"]
                )

        except Exception as erro:

            status.write(
                f"Execução interrompida: {erro}"
            )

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

            espaco_botao.empty()

            espaco_botao.button(
                "Configurar nova simulação",
                key="nova_simulacao",
                on_click=lambda: None,
            )

    # Apresenta os resultados da última execução.
    resultados = st.session_state.get("resultados")

    if resultados is not None:

        st.divider()

        # Apresenta os estados individuais.
        exibir_estados_simulacao(resultados)

        comparacoes = st.session_state.get(
            "comparacoes"
        )

        erro_comparacao = st.session_state.get(
            "erro_comparacao"
        )

        if comparacoes is not None:

            dias_comparados = st.session_state[
                "dias_simulados"
            ]

            dias_solicitados = st.session_state[
                "dias_solicitados"
            ]

            if dias_comparados == dias_solicitados:

                st.success(
                    "Comparação completa disponível."
                )

            else:

                st.warning(
                    f"Comparação parcial: "
                    f"{dias_comparados} de "
                    f"{dias_solicitados} dias solicitados."
                )

            # Apresenta a cobertura da comparação.
            with st.expander("Disponibilidade diária"):

                cobertura = (
                    comparacoes["cobertura"].copy()
                )

                # Inclui também os dias ausentes
                # nos dois métodos.
                cobertura = (
                    cobertura.set_index("dia")
                    .reindex(
                        range(dias_solicitados),
                        fill_value=False,
                    )
                    .reset_index()
                )

                cobertura["dia"] += 1

                cobertura = cobertura.rename(
                    columns={
                        "dia": "Dia",
                        "disponivel_highs": "HiGHS",
                        "disponivel_slsqp": "SLSQP",
                        "comparavel": "Comparável",
                    }
                )

                st.dataframe(
                    cobertura,
                    hide_index=True,
                )

        else:

            st.warning(
                "Comparação indisponível."
            )

            if erro_comparacao is not None:

                st.caption(erro_comparacao)

        # Navegação para a página de resultados.
        def ir_para_resultados():

            st.session_state["pagina_navegacao"] = (
                "Resultados"
            )

            # Verifica se existem resultados individuais.
            possui_resultados = any(
                resultado["estado"] in (
                    "concluida",
                    "parcial",
                )
                and resultado["simulacao"] is not None
                for resultado in resultados.values()
            )

            st.button(
                "Visualizar resultados →",
                type="primary",
                on_click=ir_para_resultados,
                key="botao_resultados_simulacao",
                disabled=not possui_resultados,
            )

elif pagina == "Resultados":

    exibir_resultados()

elif pagina == "Alimentos":

    exibir_alimentos()

elif pagina == "Análise de sensibilidade":

    exibir_sensibilidade(
        configuracao=st.session_state[
            "configuracao_alimentos"
        ]
    )

# Demais páginas, que serão implementadas posteriormente.
else:

    st.title(pagina)

    st.info("Funcionalidade em desenvolvimento.")