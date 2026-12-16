"""Gráficos e mapas (Plotly)."""
import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from shapely.geometry import shape
from shapely.ops import unary_union

from .dominio import PASTA_DADOS, Estado, Regiao

AZUL, AZUL_CLARO, DESTAQUE = "#1f5aa6", "#9dbbe0", "#c2410c"
ESCALA = ["#e8f0fb", "#b7d0ef", "#7fabe0", "#4a82c8", "#245da3", "#0f3a70"]
CORES_REGIOES = {"Norte": "#2a9d8f", "Nordeste": "#e76f51", "Centro-Oeste": "#e9a820",
                 "Sudeste": "#3d5a98", "Sul": "#8e5ea2"}


def br(valor: float, casas: int = 1) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


class Grafico:
    """Estilo comum a todos os gráficos."""

    @staticmethod
    def estilizar(fig: go.Figure, altura: int = 440) -> go.Figure:
        fig.update_layout(height=altura, margin=dict(l=10, r=30, t=30, b=10), separators=",.",
                          font=dict(size=14), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        return fig

    def ranking(self, estados: list[Estado], media: float) -> go.Figure:
        nomes = [f"{e.sigla}   {br(e.percentual_tecnico)}%" for e in estados]
        fig = go.Figure(go.Bar(
            x=[e.percentual_tecnico for e in estados], y=nomes, orientation="h",
            marker=dict(color=[AZUL if i < 3 else AZUL_CLARO for i in range(len(estados))], cornerradius=5),
            customdata=[e.regiao for e in estados],
            hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>"))
        fig.add_vline(x=media, line=dict(color=DESTAQUE, dash="dash", width=2))
        fig.add_annotation(x=media, y=1, yref="paper", yanchor="bottom", showarrow=False,
                           text=f"Média do Brasil: {br(media)}%", font_color=DESTAQUE)
        fig.update_yaxes(autorange="reversed", title=None)
        fig.update_xaxes(title=None, ticksuffix="%", gridcolor="rgba(128,128,128,.2)")
        return self.estilizar(fig, max(340, 40 * len(estados) + 80))

    def barras(self, tabela: pd.DataFrame, rotulo: str, valor: str) -> go.Figure:
        fig = px.bar(tabela, x=valor, y=rotulo, orientation="h", color_discrete_sequence=[AZUL])
        fig.update_yaxes(autorange="reversed", type="category", title=None)
        return self.estilizar(fig, max(320, 28 * len(tabela) + 100))

    def dispersao(self, tabela: pd.DataFrame, x: str, y: str, nome_x: str, nome_y: str) -> go.Figure:
        fig = px.scatter(tabela, x=x, y=y, text="sigla", color="regiao",
                         color_discrete_map=CORES_REGIOES, labels={x: nome_x, y: nome_y, "regiao": "Região"})
        fig.update_traces(textposition="top center", marker_size=11)
        return self.estilizar(fig, 500)

    def correlacao(self, matriz: pd.DataFrame) -> go.Figure:
        fig = px.imshow(matriz, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu")
        return self.estilizar(fig, 420)


class MapaBrasil:
    """Mapa coroplético por estado ou por região."""

    def __init__(self):
        with open(PASTA_DADOS / "brasil_estados.geojson", encoding="utf-8") as arquivo:
            self.geo = json.load(arquivo)
        self.formas = {f["properties"]["sigla"]: shape(f["geometry"]) for f in self.geo["features"]}

    def _base(self, siglas, valores, textos, titulo, faixa) -> go.Figure:
        sem_dado = [s for s in self.formas if s not in siglas]
        comum = dict(geojson=self.geo, featureidkey="properties.sigla")
        fig = go.Figure()
        if sem_dado:
            fig.add_trace(go.Choropleth(**comum, locations=sem_dado, z=[0] * len(sem_dado), showscale=False,
                                        colorscale=[[0, "#cfcfcf"], [1, "#cfcfcf"]], marker_line_color="white",
                                        hovertemplate="%{location}: sem dado<extra></extra>"))
        fig.add_trace(go.Choropleth(**comum, locations=siglas, z=valores, text=textos, colorscale=ESCALA,
                                    zmin=faixa[0], zmax=faixa[1], marker_line_color="white",
                                    hovertemplate="%{text}<extra></extra>",
                                    colorbar=dict(title=titulo, thickness=14, len=0.7)))
        fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
        return Grafico.estilizar(fig, 620)

    def _rotulos(self, fig, pontos, textos, tamanho):
        fig.add_trace(go.Scattergeo(
            lon=[p.x for p in pontos], lat=[p.y for p in pontos], text=textos, mode="text",
            textfont=dict(size=tamanho, color="#111", shadow="0 0 4px white, 0 0 4px white, 0 0 4px white"),
            hoverinfo="skip", showlegend=False))
        return fig

    def por_estado(self, valores: dict[str, float], titulo: str) -> go.Figure:
        siglas = [s for s in valores if s in self.formas]
        lista = [valores[s] for s in siglas]
        fig = self._base(siglas, lista, [f"<b>{s}</b><br>{titulo}: {br(valores[s])}" for s in siglas],
                         titulo, (min(lista), max(lista)))
        return self._rotulos(fig, [self.formas[s].representative_point() for s in siglas], siglas, 11)

    def por_regiao(self, regioes: list[Regiao]) -> go.Figure:
        siglas, valores, textos, pontos, rotulos = [], [], [], [], []
        for regiao in regioes:
            membros = [e.sigla for e in regiao.estados]
            if regiao.nome == "Centro-Oeste":
                membros.append("DF")  # faz parte da região, mas não entra na média
            for sigla in membros:
                siglas.append(sigla)
                valores.append(regiao.media)
                textos.append(f"<b>{regiao.nome}</b> ({sigla})<br>Média: {br(regiao.media)}%")
            pontos.append(unary_union([self.formas[s] for s in membros]).representative_point())
            rotulos.append(f"<b>{regiao.nome}<br>{br(regiao.media)}%</b>")
        fig = self._base(siglas, valores, textos, "Média (%)", (0, max(valores)))
        return self._rotulos(fig, pontos, rotulos, 14)
