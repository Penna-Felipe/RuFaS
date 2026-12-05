import pandas as pd
import plotly.graph_objects as go
from plotly.colors import qualitative


COR_HIGHS = "#2563eb"
COR_SLSQP = "#f59e0b"

def aplicar_estilo_padrao(
    figura: go.Figure,
) -> go.Figure:
    """
    Aplica a identidade visual padrão
    aos gráficos da aplicação.
    """

    figura.update_layout(
        # Fundo do gráfico.
        plot_bgcolor="#F1F5F9",
        paper_bgcolor="#FFFFFF",

        # Configuração das fontes.
        font=dict(
            family="Arial",
            size=13,
            color="#334155",
        ),

        title_font=dict(
            size=18,
            color="#1E293B",
        ),

        # Configuração da legenda.
        legend=dict(
            orientation="h",
            y=1.12,
            x=0,
            font=dict(size=13),
        ),

        # Configuração do tooltip.
        hoverlabel=dict(
            bgcolor="white",
            font_size=13,
            font_color="#1E293B",
        ),
    )

    # Configuração do eixo X.
    figura.update_xaxes(
        showgrid=True,
        gridcolor="#CBD5E1",
        gridwidth=1,
        zeroline=True,
        zerolinecolor="#94A3B8",
        showline=True,
        linecolor="#94A3B8",
        tickfont=dict(size=12),
        automargin=True,
    )

    # Configuração do eixo Y.
    figura.update_yaxes(
        showgrid=True,
        gridcolor="#CBD5E1",
        gridwidth=1,
        zeroline=True,
        zerolinecolor="#94A3B8",
        showline=True,
        linecolor="#94A3B8",
        tickfont=dict(size=12),
        automargin=True,
    )

    return figura

def grafico_comparativo(
    dataframe: pd.DataFrame,
    coluna_x: str,
    coluna_highs: str,
    coluna_slsqp: str,
    titulo: str,
    titulo_x: str,
    titulo_y: str,
) -> go.Figure:
    """
    Cria um gráfico comparativo entre HiGHS e SLSQP.

    Retorna uma figura Plotly que poderá ser
    apresentada pela interface Streamlit.
    """

    figura = go.Figure()

    # Série do HiGHS.
    figura.add_trace(
        go.Scatter(
            x=dataframe[coluna_x],
            y=dataframe[coluna_highs],
            name="HiGHS",
            mode="lines+markers",
            line=dict(
                color=COR_HIGHS,
                width=6,
            ),
            marker=dict(
                size=12,
                symbol="circle",
            ),
        )
    )

    # Série do SLSQP.
    figura.add_trace(
        go.Scatter(
            x=dataframe[coluna_x],
            y=dataframe[coluna_slsqp],
            name="SLSQP",
            mode="lines+markers",
            line=dict(
                color=COR_SLSQP,
                width=3.5,
                dash="dash",
            ),
            marker=dict(
                size=8,
                symbol="diamond",
            ),
        )
    )

    # Configura a apresentação do gráfico.
    figura.update_layout(
        title=titulo,
        xaxis_title=titulo_x,
        yaxis_title=titulo_y,
        hovermode="x unified",
        height=400,
        legend=dict(
            orientation="h",
            y=1.12,
            x=0,
        ),
        margin=dict(
            l=20,
            r=20,
            t=100,
            b=20,
        ),
    )

    figura.update_xaxes(
    tickformat="d",
    dtick=1 if len(dataframe) <= 15 else None,
    )

    figura.update_yaxes(
        separatethousands=True,
    )

    return aplicar_estilo_padrao(figura)

def grafico_barras_comparativo(
    dataframe: pd.DataFrame,
    coluna_x: str,
    coluna_highs: str,
    coluna_slsqp: str,
    titulo: str,
    titulo_x: str,
    titulo_y: str,
) -> go.Figure:
    """
    Cria um gráfico de barras agrupadas para
    comparar HiGHS e SLSQP.
    """

    figura = go.Figure()

    figura.add_trace(
        go.Bar(
            x=dataframe[coluna_x],
            y=dataframe[coluna_highs],
            name="HiGHS",
            marker_color=COR_HIGHS,
        )
    )

    figura.add_trace(
        go.Bar(
            x=dataframe[coluna_x],
            y=dataframe[coluna_slsqp],
            name="SLSQP",
            marker_color=COR_SLSQP,
        )
    )

    figura.update_layout(
        title=titulo,
        xaxis_title=titulo_x,
        yaxis_title=titulo_y,
        barmode="group",
        hovermode="x unified",
        height=400,
        legend=dict(
            orientation="h",
            y=1.12,
            x=0,
        ),
        margin=dict(
            l=20,
            r=20,
            t=100,
            b=20,
        ),
    )

    figura.update_xaxes(type="category")

    return aplicar_estilo_padrao(figura)

def grafico_barras_horizontal(
    dataframe: pd.DataFrame,
    coluna_categoria: str,
    coluna_highs: str,
    coluna_slsqp: str,
    titulo: str,
    titulo_x: str,
    titulo_y: str,
) -> go.Figure:
    """
    Cria um gráfico de barras horizontais
    comparando HiGHS e SLSQP.
    """

    figura = go.Figure()

    # Resultados do HiGHS.
    figura.add_trace(
        go.Bar(
            y=dataframe[coluna_categoria],
            x=dataframe[coluna_highs],
            name="HiGHS",
            marker_color=COR_HIGHS,
            orientation="h",
        )
    )

    # Resultados do SLSQP.
    figura.add_trace(
        go.Bar(
            y=dataframe[coluna_categoria],
            x=dataframe[coluna_slsqp],
            name="SLSQP",
            marker_color=COR_SLSQP,
            orientation="h",
        )
    )

    figura.update_layout(
        title=titulo,
        xaxis_title=titulo_x,
        yaxis_title=titulo_y,
        barmode="group",
        hovermode="y unified",
        height=max(400, len(dataframe) * 65 + 150),
        legend=dict(
            orientation="h",
            y=1.12,
            x=0,
        ),
        margin=dict(
            l=20,
            r=20,
            t=100,
            b=20,
        ),
    )

    figura.update_yaxes(
        type="category",
        autorange="reversed",
        automargin=True,
    )

    return aplicar_estilo_padrao(figura)

def gerar_cores_categorias(
    categorias: list[str],
) -> dict[str, str]:
    """
    Associa uma cor a cada categoria.

    Permite manter as mesmas cores para os
    ingredientes em diferentes gráficos.
    """

    paleta = qualitative.Dark24

    categorias_unicas = list(
        dict.fromkeys(categorias)
    )

    return {
        categoria: paleta[indice % len(paleta)]
        for indice, categoria in enumerate(
            categorias_unicas
        )
    }

def grafico_rosca(
    dataframe: pd.DataFrame,
    coluna_categoria: str,
    coluna_valor: str,
    coluna_quantidade: str,
    titulo: str,
    cores: dict[str, str],
) -> go.Figure:
    """
    Cria um gráfico de rosca representando
    a participação de cada ingrediente
    no custo total da dieta.
    """

    # Calcula o custo total da dieta.
    total = dataframe[coluna_valor].sum()

    # Ingredientes sem custo não possuem
    # participação percentual no gráfico.
    dados = dataframe[
        dataframe[coluna_valor] > 0
    ].copy()

    figura = go.Figure()

    # Adiciona as fatias da rosca.
    if not dados.empty:

        figura.add_trace(
            go.Pie(
                labels=dados[coluna_categoria],
                values=dados[coluna_valor],

                # Define o tamanho do espaço central.
                hole=0.65,

                # Preserva a ordem dos ingredientes.
                sort=False,

                direction="clockwise",

                # Apresenta os percentuais nas fatias.
                textinfo="percent",
                textposition="inside",

                # Aplica as cores dos ingredientes.
                marker=dict(
                    colors=[
                        cores[categoria]
                        for categoria in
                        dados[coluna_categoria]
                    ],
                    line=dict(
                        color="#FFFFFF",
                        width=2,
                    ),
                ),

                # Informações adicionais.
                customdata=dados[
                    coluna_quantidade
                ].to_numpy(),

                # Informações ao passar o mouse.
                hovertemplate=(
                    "<b>%{label}</b><br><br>"
                    "Custo diário: %{value:.4f}<br>"
                    "Participação: %{percent:.2%}<br>"
                    "Matéria seca: %{customdata:.4f} kg"
                    "<extra></extra>"
                ),
            )
        )

    # Apresenta o custo total no centro.
    figura.add_annotation(
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        text=(
            f"<b>{total:.2f}</b><br>"
            "<span style='font-size:12px'>"
            "Custo diário</span>"
        ),
        showarrow=False,
        font=dict(
            size=26,
            color="#1E293B",
        ),
    )

    figura.update_layout(
        title=dict(
            text=titulo,
            x=0.5,
            xanchor="center",
        ),

        height=430,

        paper_bgcolor="#FFFFFF",

        font=dict(
            family="Arial",
            size=13,
            color="#334155",
        ),

        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.15,
            yanchor="top",
            font=dict(size=11),
        ),

        margin=dict(
            l=20,
            r=20,
            t=60,
            b=100,
        ),

        hoverlabel=dict(
            bgcolor="white",
            font_size=13,
            font_color="#1E293B",
        ),

        uniformtext=dict(
            minsize=10,
            mode="hide",
        ),
    )

    return figura