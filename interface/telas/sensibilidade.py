import streamlit as st
import pandas as pd

from experimentos.analise_sensibilidade import (
    gerar_cenarios_preco,
    executar_analise_sensibilidade,
    consolidar_resultados_sensibilidade,
    calcular_indicadores_sensibilidade,
    consolidar_dietas_sensibilidade,
)

from interface.servicos.alimentos import (
    carregar_nomes_alimentos,
)

import plotly.graph_objects as go

from interface.componentes.graficos import (
    COR_HIGHS,
    COR_SLSQP,
    aplicar_estilo_padrao,
)

def executar_sensibilidade_interface(
    configuracao: dict,
    id_alimento: int,
    dias: int,
    variacao_percentual: int,
    incremento_percentual: int,
) -> None:
    """
    Executa a análise de sensibilidade pela interface
    e armazena os resultados na sessão.
    """

    # Remove os resultados da análise anterior.
    st.session_state["resultados_sensibilidade"] = None

    # Cria os componentes de acompanhamento.
    barra_progresso = st.progress(
        0,
        text="Preparando análise...",
    )

    status = st.status(
        "Executando análise de sensibilidade...",
        expanded=True,
    )

    # Recebe as notificações do backend.
    def atualizar_progresso(
        mensagem: str,
        progresso: int,
    ) -> None:

        barra_progresso.progress(
            progresso,
            text=f"{progresso}% — {mensagem}",
        )

    try:

        # Executa todos os cenários.
        resultados = executar_analise_sensibilidade(
            configuracao=configuracao,
            id_alimento=id_alimento,
            dias=dias,
            variacao_percentual=variacao_percentual,
            incremento_percentual=incremento_percentual,
            callback_progresso=atualizar_progresso,
        )

        status.write("Consolidando os resultados...")

        # Consolida os indicadores gerais.
        indicadores = consolidar_resultados_sensibilidade(
            resultados
        )

        # Calcula os coeficientes de sensibilidade.
        indicadores = calcular_indicadores_sensibilidade(
            indicadores
        )

        # Consolida a composição das dietas.
        dietas = consolidar_dietas_sensibilidade(
            resultados
        )

        # Armazena os resultados na sessão.
        st.session_state["resultados_sensibilidade"] = {
            "id_alimento": id_alimento,
            "dias": dias,
            "variacao_percentual": variacao_percentual,
            "incremento_percentual": incremento_percentual,
            "resultados": resultados,
            "indicadores": indicadores,
            "dietas": dietas,
        }

        # Verifica quantas execuções foram concluídas.
        total = len(indicadores)

        concluidas = int(
            (indicadores["estado"] == "concluida").sum()
        )

        barra_progresso.progress(
            100,
            text="Processamento finalizado.",
        )

        if concluidas == total and total > 0:

            status.update(
                label="Análise concluída com sucesso!",
                state="complete",
                expanded=False,
            )

        elif concluidas > 0:

            status.update(
                label="Análise concluída parcialmente.",
                state="complete",
                expanded=True,
            )

            status.warning(
                f"{concluidas} de {total} execuções concluídas."
            )

        else:

            status.update(
                label="Nenhuma execução completa.",
                state="error",
                expanded=True,
            )

    except Exception as erro:

        status.update(
            label="Falha na análise de sensibilidade.",
            state="error",
            expanded=True,
        )

        st.exception(erro)

def grafico_sensibilidade(
    indicadores: pd.DataFrame,
    coluna: str,
    titulo: str,
    eixo_y: str,
    incluir_referencia: bool = True,
) -> go.Figure:
    """
    Gera um gráfico comparativo de sensibilidade
    entre HiGHS e SLSQP.
    """

    figura = go.Figure()

    metodos = [
        ("highs", "HiGHS", COR_HIGHS),
        ("slsqp", "SLSQP", COR_SLSQP),
    ]

    if coluna not in indicadores.columns:
        return figura

    for metodo, nome, cor in metodos:

        dados = indicadores[
            indicadores["metodo"] == metodo
        ].copy()

        dados = dados.sort_values(
            "variacao_percentual"
        )

        # Não compara resultados de períodos incompletos.
        completos = (
            (dados["estado"] == "concluida")
            & (
                dados["dias_obtidos"]
                == dados["dias_solicitados"]
            )
        )

        dados.loc[~completos, coluna] = float("nan")
        # Arredonda os valores exclusivamente para visualização,
        # evitando destacar diferenças numéricas desprezíveis.
        dados[coluna] = dados[coluna].round(4)

        figura.add_trace(
            go.Scatter(
                x=dados["variacao_percentual"],
                y=dados[coluna],
                name=nome,
                mode="lines+markers",
                line=dict(
                    color=cor,
                    width=3,
                    dash="solid" if metodo == "highs" else "dash",
                ),
                marker=dict(
                    size=8,
                    symbol="circle" if metodo == "highs" else "diamond",
                ),
                connectgaps=False,
            )
        )

    # Destaca o cenário de referência.
    if incluir_referencia:
        figura.add_vline(
            x=0,
            line_dash="dash",
            line_color="gray",
        )

    figura.update_layout(
        title=titulo,
        xaxis_title="Variação do preço (%)",
        yaxis_title=eixo_y,
        height=400,
        hovermode="x unified",
    )

    aplicar_estilo_padrao(figura)

    return figura

def exibir_visao_geral_sensibilidade(
    indicadores: pd.DataFrame,
) -> None:
    """
    Apresenta os indicadores econômicos,
    produtivos e nutricionais dos cenários.
    """

    total = len(indicadores)

    concluidas = int(
        (indicadores["estado"] == "concluida").sum()
    )

    total_cenarios = indicadores[
        "variacao_percentual"
    ].nunique()

    coluna1, coluna2, coluna3 = st.columns(3)

    coluna1.metric(
        "Cenários analisados",
        total_cenarios,
    )

    coluna2.metric(
        "Execuções concluídas",
        f"{concluidas}/{total}",
    )

    coluna3.metric(
        "Execuções incompletas",
        total - concluidas,
    )

    if concluidas == 0:
        st.warning("Nenhuma simulação completa disponível.")
        return

    if concluidas < total:
        st.warning(
            "Os gráficos consideram somente "
            "as simulações completas."
        )

    graficos = [
        (
            "custo_total",
            "Custo alimentar",
            "Custo total",
        ),
        (
            "leite_total_kg",
            "Produção de leite",
            "Leite produzido (kg)",
        ),
        (
            "consumo_ingrediente_kg_ms",
            "Consumo do ingrediente analisado",
            "Consumo total (kg MS)",
        ),
        (
            "custo_por_kg_leite",
            "Custo alimentar por kg de leite",
            "Custo/kg de leite",
        ),
        (
            "taxa_aprovacao",
            "Aprovação nutricional",
            "Aprovação (%)",
        ),
    ]

    for inicio in range(0, len(graficos), 2):

        colunas = st.columns(2)

        for coluna_interface, grafico in zip(
            colunas,
            graficos[inicio:inicio + 2],
        ):

            coluna, titulo, eixo_y = grafico

            if coluna not in indicadores.columns:
                continue

            with coluna_interface:

                figura = grafico_sensibilidade(
                    indicadores=indicadores,
                    coluna=coluna,
                    titulo=titulo,
                    eixo_y=eixo_y,
                )

                st.plotly_chart(
                    figura,
                    use_container_width=True,
                    key=f"sensibilidade_geral_{coluna}",
                )

def exibir_coeficientes_sensibilidade(
    indicadores: pd.DataFrame,
) -> None:
    """
    Apresenta as variações percentuais e os
    coeficientes de sensibilidade dos indicadores.
    """

    opcoes = {
        "Custo alimentar": "custo_total",
        "Produção de leite": "leite_total_kg",
        "Custo por kg de leite": "custo_por_kg_leite",
        "Consumo do ingrediente": (
            "consumo_ingrediente_kg_ms"
        ),
    }

    indicador = st.selectbox(
        "Indicador analisado",
        options=list(opcoes.keys()),
        key="indicador_sensibilidade",
    )

    coluna_base = opcoes[indicador]

    coluna_variacao = (
        f"variacao_{coluna_base}_pct"
    )

    coluna_coeficiente = (
        f"sensibilidade_{coluna_base}"
    )

    coluna1, coluna2 = st.columns(2)

    with coluna1:

        figura = grafico_sensibilidade(
            indicadores=indicadores,
            coluna=coluna_variacao,
            titulo="Variação percentual do indicador",
            eixo_y="Variação (%)",
        )

        st.plotly_chart(
            figura,
            use_container_width=True,
            key="grafico_variacao_sensibilidade",
        )

    with coluna2:

        figura = grafico_sensibilidade(
            indicadores=indicadores,
            coluna=coluna_coeficiente,
            titulo="Coeficiente de sensibilidade",
            eixo_y="Elasticidade",
        )

        st.plotly_chart(
            figura,
            use_container_width=True,
            key="grafico_coeficiente_sensibilidade",
        )

    st.markdown("#### Interpretação do coeficiente")

    st.latex(
        r"S = \frac{\Delta Y / Y_0}{\Delta P / P_0}"
    )

    st.markdown(
        """
        - **S = 0:** o indicador não sofreu alteração.
        - **S > 0:** o indicador varia na mesma direção do preço.
        - **S < 0:** o indicador varia na direção oposta ao preço.
        - **|S| > 1:** resposta percentual superior à variação do preço.
        """
    )

    st.caption(
        "O coeficiente é indefinido quando a variação "
        "do preço é zero ou o indicador de referência é zero."
    )

def exibir_sensibilidade(configuracao: dict) -> None:
    """
    Exibe a página de configuração da análise
    de sensibilidade dos ingredientes.
    """

    st.title("Análise de sensibilidade")

    st.markdown(
        "Avalie o impacto das alterações nos preços dos "
        "ingredientes sobre os resultados da otimização."
    )

    # Carrega os nomes dos ingredientes.
    nomes_alimentos = carregar_nomes_alimentos()

    # Obtém os ingredientes da configuração atual.
    alimentos = {
        alimento["feed_type"]: alimento
        for alimento in configuracao["feeds"]
    }

    if not alimentos:
        st.warning("Nenhum ingrediente configurado.")
        return

    st.subheader("Configuração da análise")

    tipo_analise = st.selectbox(
        "Tipo de análise",
        options=["Preço dos ingredientes"],
    )

    # Seleciona o ingrediente que será analisado.
    id_alimento = st.selectbox(
        "Ingrediente",
        options=list(alimentos.keys()),
        format_func=lambda id: nomes_alimentos.get(
            id, f"Ingrediente {id}"
        ),
    )

    preco_base = float(
        alimentos[id_alimento]["purchased_feed_cost"]
    )

    st.metric(
        "Preço de referência por kg MS",
        f"{preco_base:.4f}",
    )

    if preco_base <= 0:
        st.warning(
            "O ingrediente precisa possuir um preço positivo "
            "para realizar a análise percentual."
        )
        return

    # Configuração dos cenários.
    coluna1, coluna2, coluna3 = st.columns(3)

    with coluna1:
        variacao_percentual = st.number_input(
            "Variação máxima (%)",
            min_value=1,
            max_value=100,
            value=20,
            step=5,
        )

    with coluna2:
        incremento_percentual = st.number_input(
            "Incremento (%)",
            min_value=1,
            max_value=int(variacao_percentual),
            value=min(10, int(variacao_percentual)),
            step=1,
        )

    with coluna3:
        dias = st.number_input(
            "Dias por cenário",
            min_value=1,
            max_value=365,
            value=1,
            step=1,
        )

    # Gera os cenários da análise.
    cenarios = gerar_cenarios_preco(
        preco_base=preco_base,
        variacao_percentual=int(variacao_percentual),
        incremento_percentual=int(incremento_percentual),
    )

    st.divider()

    st.subheader("Resumo do experimento")

    total_cenarios = len(cenarios)
    total_execucoes = total_cenarios * 2

    coluna1, coluna2, coluna3 = st.columns(3)

    coluna1.metric(
        "Cenários",
        total_cenarios,
    )

    coluna2.metric(
        "Execuções do RuFaS",
        total_execucoes,
    )

    coluna3.metric(
        "Total de dias simulados",
        total_execucoes * dias,
    )

    # Apresenta os preços de cada cenário.
    tabela_cenarios = pd.DataFrame(cenarios)

    st.dataframe(
        tabela_cenarios.rename(columns={
            "variacao_percentual": "Variação (%)",
            "preco_base": "Preço de referência",
            "preco_cenario": "Preço do cenário",
        }),
        hide_index=True,
        use_container_width=True,
    )

    st.info(
        "Cada cenário será executado independentemente "
        "com HiGHS e SLSQP, mantendo os demais "
        "parâmetros constantes."
    )

    st.divider()

    st.subheader("Execução da análise")

    # Reutiliza a validação alimentar existente.
    from interface.telas.simulacao import (
        exibir_validacao_simulacao,
    )

    with st.expander(
        "Validação da configuração alimentar",
        expanded=True,
    ):

        analise_autorizada = exibir_validacao_simulacao()

    # Reserva um espaço para o botão.
    espaco_botao = st.empty()

    executar = espaco_botao.button(
        "Executar análise de sensibilidade",
        type="primary",
        key="executar_sensibilidade",
        disabled=not analise_autorizada,
    )

    if executar and analise_autorizada:

        espaco_botao.button(
            "Análise em andamento...",
            disabled=True,
            key="sensibilidade_em_andamento",
        )

        try:

            executar_sensibilidade_interface(
                configuracao=configuracao,
                id_alimento=id_alimento,
                dias=int(dias),
                variacao_percentual=int(
                    variacao_percentual
                ),
                incremento_percentual=int(
                    incremento_percentual
                ),
            )

        finally:

            espaco_botao.empty()

            espaco_botao.button(
                "Configurar nova análise",
                key="nova_analise_sensibilidade",
                on_click=lambda: None,
            )

    # Recupera os resultados armazenados na sessão.
    resultado = st.session_state.get(
        "resultados_sensibilidade"
    )

    if resultado is not None:

        st.divider()

        st.subheader("Resultados da última análise")

        nome_alimento = nomes_alimentos.get(
            resultado["id_alimento"],
            f"Ingrediente {resultado['id_alimento']}",
        )

        st.caption(
            f"Ingrediente: {nome_alimento} | "
            f"Dias por cenário: {resultado['dias']} | "
            f"Variação: ±{resultado['variacao_percentual']}% | "
            f"Incremento: {resultado['incremento_percentual']}%"
        )

        indicadores = resultado["indicadores"]

        aba_geral, aba_sensibilidade = st.tabs([
            "Visão geral",
            "Sensibilidade",
        ])

        with aba_geral:

            exibir_visao_geral_sensibilidade(
                indicadores
            )

        with aba_sensibilidade:

            exibir_coeficientes_sensibilidade(
                indicadores
            )

        colunas = {
            "variacao_percentual": "Variação (%)",
            "metodo": "Método",
            "preco_cenario": "Preço/kg MS",
            "estado": "Estado",
            "custo_total": "Custo total",
            "leite_total_kg": "Produção de leite (kg)",
            "taxa_aprovacao": "Aprovação (%)",
            "consumo_ingrediente_kg_ms": "Consumo (kg MS)",
            "sensibilidade_custo_total": "Sensibilidade do custo",
        }

        colunas_disponiveis = [
            coluna
            for coluna in colunas
            if coluna in indicadores.columns
        ]

        st.dataframe(
            indicadores[colunas_disponiveis]
            .rename(columns=colunas)
            .round(4),
            hide_index=True,
            use_container_width=True,
        )
