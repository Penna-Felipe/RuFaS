import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from experimentos.extrair_resultados import (
    gerar_resumo_simulacao,
    obter_dias_simulados,
    filtrar_simulacao_por_dias,
    gerar_resumo_computacional,
    resumir_otimizacao_por_baia,
)

from interface.componentes.graficos import (
    aplicar_estilo_padrao,
    COR_HIGHS,
    COR_SLSQP,
    gerar_cores_categorias,
    grafico_rosca,
)
from interface.telas.dietas import CATEGORIAS

from interface.servicos.alimentos import (
    carregar_nomes_alimentos,
)

from interface.telas.nutricao import NUTRIENTES

METODOS = {
    "highs": {
        "nome": "HiGHS",
        "descricao": "Programação linear iterativa",
        "cor": COR_HIGHS,
        "cor_streamlit": "blue",
    },
    "slsqp": {
        "nome": "SLSQP",
        "descricao": "Programação não linear",
        "cor": COR_SLSQP,
        "cor_streamlit": "orange",
    },
}

def exibir_indicadores_individuais(
    resumo: dict,
    metodo: str,
) -> None:
    """
    Apresenta os principais indicadores econômicos,
    produtivos e nutricionais de um otimizador.
    """

    configuracao = METODOS[metodo]

    nome = configuracao["nome"]

    descricao = configuracao["descricao"]

    cor = configuracao["cor_streamlit"]

    with st.container(border=True):

        st.markdown(
            f"### :{cor}[{nome}] — {descricao}"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Custo total de alimentação",
            f"{resumo['custo_total']:,.2f}",
        )

        col2.metric(
            "Produção total de leite",
            f"{resumo['leite_total_kg']:,.2f} kg",
        )

        col3.metric(
            "Matéria seca consumida",
            f"{resumo['materia_seca_total_kg']:,.2f} kg",
        )

        st.divider()

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Custo médio diário",
            f"{resumo['custo_medio_diario']:,.2f}",
        )

        custo_leite = resumo["custo_por_kg_leite"]

        col5.metric(
            "Custo por kg de leite",
            (
                f"{custo_leite:.4f}"
                if custo_leite is not None
                else "Indisponível"
            ),
        )

        col6.metric(
            "Dietas aprovadas",
            f"{resumo['dietas_aprovadas']}/"
            f"{resumo['dietas_avaliadas']}",
        )

def grafico_individual(
    dataframe: pd.DataFrame,
    coluna_x: str,
    coluna_y: str,
    titulo: str,
    titulo_x: str,
    titulo_y: str,
    metodo: str,
) -> go.Figure:
    """
    Cria um gráfico de linha para apresentar
    os resultados de um único otimizador.
    """

    configuracao = METODOS[metodo]

    figura = go.Figure()

    figura.add_trace(
        go.Scatter(
            x=dataframe[coluna_x],
            y=dataframe[coluna_y],
            name=configuracao["nome"],
            mode="lines+markers",
            line={
                "color": configuracao["cor"],
                "width": 4,
            },
            marker={
                "size": 9,
            },
            connectgaps=False,
        )
    )

    figura.update_layout(
        title=titulo,
        xaxis_title=titulo_x,
        yaxis_title=titulo_y,
        hovermode="x unified",
        height=400,
        showlegend=False,
        margin={
            "l": 20,
            "r": 20,
            "t": 60,
            "b": 20,
        },
    )

    if dataframe[coluna_x].nunique() <= 15:

        figura.update_xaxes(
            dtick=1,
            tickformat="d",
        )

    return aplicar_estilo_padrao(figura)

def exibir_visao_geral_individual(
    simulacao: dict[str, pd.DataFrame],
    metodo: str,
) -> None:
    """
    Apresenta os resultados econômicos e produtivos
    de um único método de otimização.
    """

    # Identifica os dias disponíveis.
    dias = obter_dias_simulados(simulacao)

    if not dias:

        st.warning(
            "Nenhum resultado diário disponível."
        )

        return

    # Preserva somente os dados do período disponível.
    simulacao = filtrar_simulacao_por_dias(
        simulacao,
        dias,
    )

    # Reúne produção e custos diários.
    dados = simulacao["producao"].merge(
        simulacao["custos_rebanho"],
        on="dia",
        how="outer",
        validate="one_to_one",
        indicator=True,
    )

    # Impede a geração de indicadores econômicos
    # quando existirem dias com dados incompletos.
    if (dados["_merge"] != "both").any():

        st.warning(
            "Existem dias com informações "
            "de produção ou custos incompletas."
        )

        return

    dados = (
        dados.drop(columns="_merge")
        .sort_values("dia")
        .reset_index(drop=True)
    )

    # Reutiliza os cálculos existentes no backend.
    resumo = gerar_resumo_simulacao(simulacao)

    exibir_indicadores_individuais(
        resumo,
        metodo,
    )

    st.divider()

    # Ajusta a numeração visual dos dias.
    dados["dia_exibicao"] = dados["dia"] + 1

    # Calcula o custo acumulado.
    dados["custo_acumulado"] = (
        dados["custo_rebanho"].cumsum()
    )

    # Gráfico de produção de leite.
    figura_leite = grafico_individual(
        dataframe=dados,
        coluna_x="dia_exibicao",
        coluna_y="leite_kg",
        titulo="Produção diária de leite",
        titulo_x="Dia da simulação",
        titulo_y="Produção de leite (kg)",
        metodo=metodo,
    )

    # Gráfico de custo diário.
    figura_custo = grafico_individual(
        dataframe=dados,
        coluna_x="dia_exibicao",
        coluna_y="custo_rebanho",
        titulo="Custo diário de alimentação",
        titulo_x="Dia da simulação",
        titulo_y="Custo diário",
        metodo=metodo,
    )

    col1, col2 = st.columns(2)

    with col1:

        st.plotly_chart(
            figura_leite,
            use_container_width=True,
        )

    with col2:

        st.plotly_chart(
            figura_custo,
            use_container_width=True,
        )

    # Gráfico de custo acumulado.
    figura_acumulado = grafico_individual(
        dataframe=dados,
        coluna_x="dia_exibicao",
        coluna_y="custo_acumulado",
        titulo="Custo acumulado de alimentação",
        titulo_x="Dia da simulação",
        titulo_y="Custo acumulado",
        metodo=metodo,
    )

    st.plotly_chart(
        figura_acumulado,
        use_container_width=True,
    )

    with st.expander(
        "Visualizar resultados diários detalhados"
    ):

        st.dataframe(
            dados,
            hide_index=True,
        )

def grafico_barras_individual(
    dataframe: pd.DataFrame,
    coluna_categoria: str,
    coluna_valor: str,
    titulo: str,
    titulo_x: str,
    titulo_y: str,
    metodo: str,
) -> go.Figure:
    """
    Cria um gráfico de barras horizontais
    para um único método de otimização.
    """

    configuracao = METODOS[metodo]

    figura = go.Figure()

    figura.add_trace(
        go.Bar(
            y=dataframe[coluna_categoria],
            x=dataframe[coluna_valor],
            orientation="h",
            name=configuracao["nome"],
            marker_color=configuracao["cor"],
        )
    )

    figura.update_layout(
        title=titulo,
        xaxis_title=titulo_x,
        yaxis_title=titulo_y,
        showlegend=False,
        height=max(
            400,
            len(dataframe) * 45 + 150,
        ),
        margin={
            "l": 20,
            "r": 20,
            "t": 60,
            "b": 20,
        },
    )

    figura.update_yaxes(
        type="category",
        autorange="reversed",
        automargin=True,
    )

    return aplicar_estilo_padrao(figura)

def exibir_dietas_individuais(
    simulacao: dict[str, pd.DataFrame],
    metodo: str,
) -> None:
    """
    Apresenta a composição e o custo das dietas
    encontradas por um único otimizador.
    """

    st.subheader("Composição das dietas")

    # Recupera as quantidades e os custos.
    dietas = simulacao["custos"].copy()

    if dietas.empty:

        st.warning(
            "Nenhuma dieta disponível para análise."
        )

        return

    # Identifica os dias disponíveis.
    dias = sorted(
        dietas["dia"].unique().tolist()
    )

    coluna_dia, coluna_baia = st.columns(2)

    # Seleciona o dia da simulação.
    with coluna_dia:

        dia = st.selectbox(
            "Dia da simulação",
            options=dias,
            format_func=lambda valor: (
                f"Dia {valor + 1}"
            ),
            key=f"dia_dieta_individual_{metodo}",
        )

    dados_dia = dietas[
        dietas["dia"] == dia
    ].copy()

    # Identifica as baias disponíveis no dia.
    baias = (
        dados_dia[["id_baia", "categoria"]]
        .drop_duplicates()
        .sort_values("id_baia")
    )

    opcoes_baias = {
        (linha.id_baia, linha.categoria): (
            f"Baia {linha.id_baia} — "
            f"{CATEGORIAS.get(linha.categoria, linha.categoria)}"
        )
        for linha in baias.itertuples(index=False)
    }

    # Seleciona a baia.
    with coluna_baia:

        baia = st.selectbox(
            "Baia",
            options=list(opcoes_baias),
            format_func=lambda valor: (
                opcoes_baias[valor]
            ),
            key=f"baia_dieta_individual_{metodo}",
        )

    id_baia, categoria = baia

    # Seleciona os ingredientes da dieta.
    dados = dados_dia[
        (dados_dia["id_baia"] == id_baia)
        & (dados_dia["categoria"] == categoria)
    ].copy()

    # Associa os nomes dos ingredientes.
    nomes_alimentos = carregar_nomes_alimentos()

    dados["ingrediente"] = (
        dados["id_alimento"].map(nomes_alimentos)
    )

    dados["ingrediente"] = dados[
        "ingrediente"
    ].fillna(
        "Ingrediente "
        + dados["id_alimento"].astype(str)
    )

    # Calcula os indicadores da dieta selecionada.
    materia_seca_animal = dados[
        "kg_ms_animal"
    ].sum()

    custo_animal = dados[
        "custo_animal"
    ].sum()

    materia_seca_baia = dados[
        "kg_ms_baia"
    ].sum()

    custo_baia = dados[
        "custo_baia"
    ].sum()

    # Apresenta os indicadores.
    with st.container(border=True):

        col1, col2 = st.columns(2)

        col1.metric(
            "Matéria seca por animal",
            f"{materia_seca_animal:.4f} kg",
        )

        col2.metric(
            "Custo diário por animal",
            f"{custo_animal:.4f}",
        )

        col3, col4 = st.columns(2)

        col3.metric(
            "Matéria seca total da baia",
            f"{materia_seca_baia:.4f} kg",
        )

        col4.metric(
            "Custo diário da baia",
            f"{custo_baia:.4f}",
        )

    st.divider()

    # Organiza os ingredientes por quantidade.
    dados = dados.sort_values(
        "kg_ms_animal",
        ascending=False,
    )

    # Gráfico de composição da dieta.
    figura_composicao = grafico_barras_individual(
        dataframe=dados,
        coluna_categoria="ingrediente",
        coluna_valor="kg_ms_animal",
        titulo="Composição da dieta por animal",
        titulo_x="kg de matéria seca / animal / dia",
        titulo_y="Ingrediente",
        metodo=metodo,
    )

    st.plotly_chart(
        figura_composicao,
        use_container_width=True,
        key=f"composicao_individual_{metodo}",
    )

    st.divider()

    st.subheader("Distribuição do custo alimentar")

    st.caption(
        "Participação de cada ingrediente "
        "no custo diário por animal."
    )

    # Gera as cores dos ingredientes.
    cores = gerar_cores_categorias(
        dados.sort_values("id_alimento")[
            "ingrediente"
        ].tolist()
    )

    # Cria o gráfico de rosca.
    if custo_animal > 0:

        figura_custos = grafico_rosca(
            dataframe=dados,
            coluna_categoria="ingrediente",
            coluna_valor="custo_animal",
            coluna_quantidade="kg_ms_animal",
            titulo="Custo diário por ingrediente",
            cores=cores,
        )

        st.plotly_chart(
            figura_custos,
            use_container_width=True,
            key=f"rosca_individual_{metodo}",
        )

    else:

        st.info(
            "Não existem custos positivos "
            "na dieta selecionada."
        )

    st.caption(
        "Ingredientes com custo zero continuam "
        "presentes no gráfico de composição."
    )

    # Apresenta a tabela detalhada.
    with st.expander(
        "Visualizar composição detalhada"
    ):

        st.dataframe(
            dados,
            hide_index=True,
        )

def grafico_balanco_individual(
    dados: pd.Series,
    metodo: str,
) -> go.Figure:
    """
    Compara a exigência nutricional com a oferta
    da dieta encontrada pelo otimizador.
    """

    configuracao = METODOS[metodo]

    figura = go.Figure()

    # Representa a exigência nutricional.
    figura.add_trace(
        go.Bar(
            x=["Exigência"],
            y=[dados["exigencia"]],
            name="Exigência",
            marker_color="#94a3b8",
            text=[f"{dados['exigencia']:.4f}"],
            textposition="outside",
        )
    )

    # Representa a oferta da dieta.
    figura.add_trace(
        go.Bar(
            x=["Oferta"],
            y=[dados["oferta"]],
            name="Oferta",
            marker_color=configuracao["cor"],
            text=[f"{dados['oferta']:.4f}"],
            textposition="outside",
        )
    )

    figura.update_layout(
        title="Exigência e oferta nutricional",
        yaxis_title=dados["unidade"],
        showlegend=False,
        height=400,
        bargap=0.45,
        margin={
            "l": 20,
            "r": 20,
            "t": 60,
            "b": 20,
        },
    )

    return aplicar_estilo_padrao(figura)

def exibir_restricoes_nutricionais(
    avaliacao: pd.DataFrame,
) -> None:
    """
    Apresenta as margens e os estados de aprovação
    das restrições avaliadas pelo RuFaS.
    """

    st.subheader("Avaliação das restrições")

    if avaliacao.empty:

        st.info(
            "Nenhuma restrição nutricional registrada."
        )

        return

    dados = avaliacao.copy()

    # Contabiliza os resultados da avaliação.
    total = len(dados)

    aprovadas = int(
        (dados["aprovado"] == True).sum()
    )

    reprovadas = int(
        (dados["aprovado"] == False).sum()
    )

    desconhecidas = total - aprovadas - reprovadas

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Restrições avaliadas",
        total,
    )

    col2.metric(
        "Restrições aprovadas",
        aprovadas,
    )

    col3.metric(
        "Restrições reprovadas",
        reprovadas,
    )

    if desconhecidas > 0:

        st.warning(
            f"{desconhecidas} restrição(ões) "
            "com estado desconhecido."
        )

    # Destaca as restrições reprovadas.
    if reprovadas > 0:

        st.warning(
            "Foram identificadas restrições "
            "nutricionais não atendidas."
        )

        dados_reprovados = dados[
            dados["aprovado"] == False
        ]

        st.dataframe(
            dados_reprovados[
                ["restricao", "margem", "unidade"]
            ],
            hide_index=True,
        )

    # Ordena os registros reprovados primeiro.
    dados = dados.sort_values(
        ["aprovado", "restricao"],
        ascending=[True, True],
    )

    dados["situacao"] = dados["aprovado"].map({
        True: "Aprovada",
        False: "Reprovada",
    }).fillna("Desconhecida")

    with st.expander(
        "Visualizar todas as restrições nutricionais"
    ):

        st.dataframe(
            dados[
                [
                    "restricao",
                    "margem",
                    "unidade",
                    "situacao",
                ]
            ],
            hide_index=True,
            column_config={
                "restricao": "Restrição",
                "margem": st.column_config.NumberColumn(
                    "Margem",
                    format="%.6f",
                ),
                "unidade": "Unidade",
                "situacao": "Situação",
            },
        )

    st.caption(
        "As margens e os estados de aprovação "
        "são provenientes do avaliador original "
        "do RuFaS."
    )

def exibir_nutricao_individual(
    simulacao: dict[str, pd.DataFrame],
    metodo: str,
) -> None:
    """
    Apresenta o balanço nutricional e a avaliação
    das dietas de um único otimizador.
    """

    st.subheader("Análise nutricional")

    balanco = simulacao["balanco"].copy()

    validacao = simulacao["validacao"].copy()

    avaliacao = simulacao["avaliacao"].copy()

    if balanco.empty:

        st.warning(
            "Nenhum balanço nutricional disponível."
        )

        return

    # Identifica os dias disponíveis.
    dias = sorted(
        balanco["dia"].unique().tolist()
    )

    col_dia, col_baia, col_nutriente = st.columns(3)

    # Seleciona o dia.
    with col_dia:

        dia = st.selectbox(
            "Dia da simulação",
            options=dias,
            format_func=lambda valor: (
                f"Dia {valor + 1}"
            ),
            key=f"dia_nutricao_individual_{metodo}",
        )

    dados_dia = balanco[
        balanco["dia"] == dia
    ].copy()

    # Identifica as baias disponíveis.
    baias = (
        dados_dia[["id_baia", "categoria"]]
        .drop_duplicates()
        .sort_values("id_baia")
    )

    opcoes_baias = {
        (linha.id_baia, linha.categoria): (
            f"Baia {linha.id_baia} — "
            f"{CATEGORIAS.get(linha.categoria, linha.categoria)}"
        )
        for linha in baias.itertuples(index=False)
    }

    # Seleciona a baia.
    with col_baia:

        baia = st.selectbox(
            "Baia",
            options=list(opcoes_baias),
            format_func=lambda valor: (
                opcoes_baias[valor]
            ),
            key=f"baia_nutricao_individual_{metodo}",
        )

    id_baia, categoria = baia

    # Filtra o balanço nutricional da baia.
    dados_baia = dados_dia[
        (dados_dia["id_baia"] == id_baia)
        & (dados_dia["categoria"] == categoria)
    ].copy()

    # Identifica os nutrientes disponíveis.
    nutrientes = dados_baia[
        "nutriente"
    ].unique().tolist()

    # Seleciona o nutriente.
    with col_nutriente:

        nutriente = st.selectbox(
            "Nutriente",
            options=nutrientes,
            format_func=lambda valor: (
                NUTRIENTES.get(valor, valor)
            ),
            key=f"nutriente_individual_{metodo}",
        )

    dados = dados_baia[
        dados_baia["nutriente"] == nutriente
    ]

    if len(dados) != 1:

        st.warning(
            "Registro nutricional ausente "
            "ou duplicado."
        )

        return

    registro = dados.iloc[0]

    unidade = registro["unidade"]

    # Apresenta os indicadores nutricionais.
    with st.container(border=True):

        st.markdown(
            f"### {NUTRIENTES.get(nutriente, nutriente)}"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Exigência nutricional",
            f"{registro['exigencia']:.4f} {unidade}",
        )

        col2.metric(
            "Oferta nutricional",
            f"{registro['oferta']:.4f} {unidade}",
        )

        col3.metric(
            "Diferença",
            f"{registro['diferenca']:+.4f} {unidade}",
        )

        percentual = registro["diferenca_percentual"]

        if pd.notna(percentual):

            st.caption(
                f"Diferença percentual: "
                f"{percentual:+.4f}%"
            )

    # Apresenta o gráfico nutricional.
    figura = grafico_balanco_individual(
        registro,
        metodo,
    )

    st.plotly_chart(
        figura,
        use_container_width=True,
        key=f"balanco_individual_{metodo}",
    )

    st.divider()

    st.subheader("Validação nutricional da dieta")

    # Recupera a aprovação geral da dieta.
    validacao_baia = validacao[
        (validacao["dia"] == dia)
        & (validacao["id_baia"] == id_baia)
        & (validacao["categoria"] == categoria)
    ]

    if len(validacao_baia) != 1:

        st.warning(
            "Validação nutricional indisponível "
            "ou com registros duplicados."
        )

    else:

        aprovada = validacao_baia.iloc[0][
            "dieta_aprovada"
        ]

        if pd.isna(aprovada):

            st.warning(
                "Estado de aprovação desconhecido."
            )

        elif aprovada:

            st.success(
                "Dieta aprovada pelo avaliador nutricional."
            )

        else:

            st.error(
                "Dieta reprovada pelo avaliador nutricional."
            )

    # Recupera as restrições avaliadas.
    avaliacao_baia = avaliacao[
        (avaliacao["dia"] == dia)
        & (avaliacao["id_baia"] == id_baia)
        & (avaliacao["categoria"] == categoria)
    ].copy()

    # Reutiliza a função que você já adicionou.
    exibir_restricoes_nutricionais(
        avaliacao_baia
    )

    with st.expander(
        "Visualizar balanço nutricional completo"
    ):

        st.dataframe(
            dados_baia,
            hide_index=True,
        )

def exibir_desempenho_individual(
    simulacao: dict[str, pd.DataFrame],
    resultado: dict,
    metodo: str,
) -> None:
    """
    Apresenta o desempenho computacional
    de um único método de otimização.
    """

    st.subheader("Desempenho computacional")

    # Recupera as métricas registradas.
    metricas = simulacao[
        "metricas_otimizacao"
    ].copy()

    execucao = resultado["execucao"]

    # Apresenta o período disponível.
    dias = obter_dias_simulados(simulacao)

    st.caption(
        f"Resultados disponíveis: {len(dias)} dia(s)."
    )

    # Tempo total do processo do RuFaS.
    tempo_total = (
        execucao["tempo_total"]
        if execucao is not None
        else None
    )

    if metricas.empty:

        st.metric(
            "Tempo total de execução",
            (
                f"{tempo_total:.4f} s"
                if tempo_total is not None
                else "Indisponível"
            ),
        )

        st.warning(
            "Nenhuma tentativa de otimização registrada."
        )

        return

    # Reutiliza os cálculos do backend.
    resumo = gerar_resumo_computacional(
        metricas
    )

    configuracao = METODOS[metodo]

    nome = configuracao["nome"]

    cor = configuracao["cor_streamlit"]

    # Indicadores computacionais.
    with st.container(border=True):

        st.markdown(
            f"### :{cor}[{nome}]"
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Tempo total de execução",
            (
                f"{tempo_total:.4f} s"
                if tempo_total is not None
                else "Indisponível"
            ),
        )

        col2.metric(
            "Tempo de otimização registrado",
            f"{resumo['tempo_otimizacao_s']:.4f} s",
        )

        col3, col4 = st.columns(2)

        col3.metric(
            "Tempo médio por tentativa",
            f"{resumo['tempo_medio_tentativa_ms']:.4f} ms",
        )

        col4.metric(
            "Taxa de sucesso",
            f"{resumo['taxa_sucesso_tentativas']:.2f}%",
        )

        st.divider()

        col5, col6, col7 = st.columns(3)

        col5.metric(
            "Total de tentativas",
            resumo["total_tentativas"],
        )

        col6.metric(
            "Tentativas bem-sucedidas",
            resumo["tentativas_sucesso"],
        )

        col7.metric(
            "Tentativas malsucedidas",
            resumo["tentativas_falha"],
        )

    st.caption(
        "O tempo total corresponde à execução do RuFaS. "
        "O tempo de otimização considera todas as "
        "tentativas disponíveis nos registros extraídos."
    )

    st.divider()

    # Resume os tempos por baia.
    desempenho_baias = resumir_otimizacao_por_baia(
        metricas
    )

    # Identifica as categorias animais.
    desempenho_baias["nome_baia"] = (
        desempenho_baias.apply(
            lambda linha: (
                f"Baia {linha['id_baia']} — "
                f"{CATEGORIAS.get(linha['categoria'], linha['categoria'])}"
            ),
            axis=1,
        )
    )

    # Converte os tempos para milissegundos.
    desempenho_baias["tempo_ms"] = (
        desempenho_baias["tempo_otimizacao_s"]
        * 1000
    )

    # Gráfico de desempenho por baia.
    figura_baias = grafico_barras_individual(
        dataframe=desempenho_baias,
        coluna_categoria="nome_baia",
        coluna_valor="tempo_ms",
        titulo="Tempo acumulado de otimização por baia",
        titulo_x="Tempo (ms)",
        titulo_y="Baia",
        metodo=metodo,
    )

    st.plotly_chart(
        figura_baias,
        use_container_width=True,
        key=f"desempenho_baias_individual_{metodo}",
    )

    # Agrupa os tempos por dia.
    diario = (
        metricas.groupby(
            "dia",
            as_index=False,
        )["tempo_otimizacao"]
        .sum()
        .sort_values("dia")
    )

    diario["dia_exibicao"] = diario["dia"] + 1

    diario["tempo_ms"] = (
        diario["tempo_otimizacao"] * 1000
    )

    # Gráfico de desempenho diário.
    figura_diaria = grafico_individual(
        dataframe=diario,
        coluna_x="dia_exibicao",
        coluna_y="tempo_ms",
        titulo="Tempo diário de otimização",
        titulo_x="Dia da simulação",
        titulo_y="Tempo (ms)",
        metodo=metodo,
    )

    st.plotly_chart(
        figura_diaria,
        use_container_width=True,
        key=f"desempenho_diario_individual_{metodo}",
    )

    st.divider()

    st.subheader("Histórico de otimização")

    # Identifica tentativas malsucedidas.
    falhas = metricas[
        metricas["sucesso"] == False
    ].copy()

    if not falhas.empty:

        st.warning(
            f"Foram registradas {len(falhas)} "
            "tentativas malsucedidas."
        )

        falhas["dia"] += 1

        with st.expander(
            "Visualizar tentativas malsucedidas"
        ):

            st.dataframe(
                falhas,
                hide_index=True,
            )

    else:

        st.success(
            "Todas as tentativas registradas "
            "foram bem-sucedidas."
        )

    # Apresenta o desempenho detalhado por baia.
    with st.expander(
        "Visualizar desempenho detalhado por baia"
    ):

        st.dataframe(
            desempenho_baias,
            hide_index=True,
        )

    # Apresenta todas as tentativas.
    with st.expander(
        "Visualizar todas as tentativas de otimização"
    ):

        historico = metricas.copy()

        historico["dia"] += 1

        st.dataframe(
            historico,
            hide_index=True,
        )