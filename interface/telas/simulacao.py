import streamlit as st

from interface.servicos.alimentos import (
    carregar_biblioteca_nrc,
    carregar_configuracao_alimentos,
)

from interface.servicos.validacoes import (
    validar_configuracao_alimentar,
)


def exibir_validacao_simulacao() -> bool:
    """
    Valida a configuração alimentar antes da simulação.

    Retorna True quando a execução estiver autorizada
    e False quando houver erros ou avisos não confirmados.
    """

    # Inicializa a configuração caso o usuário
    # ainda não tenha acessado a página de alimentos.
    if "configuracao_alimentos" not in st.session_state:

        st.session_state["configuracao_alimentos"] = (
            carregar_configuracao_alimentos()
        )

    configuracao = st.session_state[
        "configuracao_alimentos"
    ]

    estoque = st.session_state.get(
        "estoque_alimentos", {}
    )

    biblioteca = carregar_biblioteca_nrc()

    # Executa nossa validação centralizada.
    resultado = validar_configuracao_alimentar(
        configuracao=configuracao,
        biblioteca=biblioteca,
        estoque=estoque,
    )

    erros = resultado["erros"]
    avisos = resultado["avisos"]

    st.subheader("Validação da configuração")

    # Permite retornar à configuração alimentar.
    def revisar_alimentos():

        st.session_state["pagina_navegacao"] = (
            "Alimentos"
        )

    # Bloqueia a simulação caso existam erros.
    if erros:

        st.error(
            f"Foram encontrados {len(erros)} "
            "erros na configuração alimentar."
        )

        for erro in erros:

            st.error(erro)

        for aviso in avisos:

            st.warning(aviso)

        st.button(
            "Revisar configuração alimentar",
            on_click=revisar_alimentos,
        )

        return False

    # Solicita confirmação caso existam avisos.
    if avisos:

        st.warning(
            f"Foram encontrados {len(avisos)} "
            "avisos na configuração alimentar."
        )

        for aviso in avisos:

            st.warning(aviso)

        st.button(
            "Revisar configuração alimentar",
            on_click=revisar_alimentos,
        )

        confirmar = st.checkbox(
            "Estou ciente dos avisos e desejo "
            "continuar com a simulação."
        )

        return confirmar

    # Configuração sem problemas estruturais.
    st.success(
        "Configuração alimentar pronta para simulação!"
    )

    return True

def exibir_estados_simulacao(
    resultados: dict,
) -> None:
    """
    Apresenta o estado individual das simulações
    realizadas pelos dois otimizadores.
    """

    st.subheader("Resultado da execução")

    col_highs, col_slsqp = st.columns(2)

    metodos = [
        ("highs", "HiGHS", "blue", col_highs),
        ("slsqp", "SLSQP", "orange", col_slsqp),
    ]

    for metodo, nome, cor, coluna in metodos:

        resultado = resultados[metodo]

        estado = resultado["estado"]

        dias_solicitados = resultado["dias_solicitados"]

        dias_obtidos = resultado["dias_obtidos"]

        execucao = resultado["execucao"]

        with coluna:

            with st.container(border=True):

                st.markdown(
                    f"### :{cor}[{nome}]"
                )

                # Apresenta o estado da simulação.
                if estado == "concluida":

                    st.success("Simulação concluída")

                elif estado == "parcial":

                    st.warning("Simulação parcial")

                else:

                    st.error("Falha na simulação")

                # Apresenta a quantidade de dias.
                if dias_obtidos is not None:

                    st.metric(
                        "Dias disponíveis",
                        f"{dias_obtidos}/{dias_solicitados}",
                    )

                    percentual = min(
                        dias_obtidos / dias_solicitados,
                        1.0,
                    )

                    st.progress(percentual)

                else:

                    st.metric(
                        "Dias disponíveis",
                        "Indeterminado",
                    )

                # Apresenta o tempo total de execução.
                if execucao is not None:

                    st.metric(
                        "Tempo total de execução",
                        f"{execucao['tempo_total']:.2f} s",
                    )

                else:

                    st.caption(
                        "Tempo de execução indisponível."
                    )

                # Disponibiliza informações adicionais.
                if resultado["erro"] is not None:

                    with st.expander("Detalhes da ocorrência"):

                        st.write(resultado["erro"])