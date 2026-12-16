"""Aplicativo Streamlit. Execute com:  streamlit run app.py"""
from pathlib import Path

import streamlit as st

from educacao.dominio import BaseEducacional
from educacao.leitores import SIGLAS, AnalisadorTexto, LeitorArquivo
from educacao.modelos import AnalisadorCorrelacao, ModeloRegressao
from educacao.visualizacao import Grafico, MapaBrasil, br

NOMES = {"percentual_tecnico": "Alunos em curso técnico (%)", "ideb": "Ideb 2023",
         "renda": "Renda per capita 2024 (R$)"}


class Aplicacao:
    def __init__(self):
        self.base = BaseEducacional()
        self.tabela = self.base.como_tabela()
        self.grafico = Grafico()
        self.mapa = MapaBrasil()

    def executar(self):
        st.title("📊 Alunos do Ensino Médio em Cursos Técnicos")
        st.write("Percentual de alunos do ensino médio da rede pública matriculados em cursos técnicos "
                 "(Inep, Censo Escolar 2024), comparado com o Ideb e a renda de cada estado.")
        paginas = {"Visão geral": self.visao_geral, "Mapa": self.mapas, "Análise aprofundada": self.analise,
                   "Analisar meu arquivo": self.arquivo, "Fontes e classes": self.sobre}
        for aba, pagina in zip(st.tabs(list(paginas)), paginas.values()):
            with aba:
                pagina()

    def visao_geral(self):
        media = self.base.MEDIA_BRASIL
        regioes = self.base.regioes
        melhor = regioes[0]
        lider = self.base.ranking(1)[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Estados analisados", len(self.base.estados))
        c2.metric("Média nacional", f"{br(media)}%")
        c3.metric("Estado líder", f"{lider.sigla} ({br(lider.percentual_tecnico)}%)")
        c4.metric("Região com maior média", melhor.nome)

        quantidade = st.slider("Quantos estados mostrar no ranking?", 5, len(self.base.estados), 10)
        st.subheader(f"Top {quantidade} estados (2024)")
        st.caption("% dos alunos do ensino médio da rede pública em curso técnico. Os 3 primeiros em destaque.")
        st.plotly_chart(self.grafico.ranking(self.base.ranking(quantidade), media), width="stretch")

        st.subheader("Média por região")
        st.dataframe([{"Região": r.nome, "Média": f"{br(r.media)}%", "Estados": len(r.estados)} for r in regioes],
                     hide_index=True, width="stretch")
        acima = melhor.acima_de(media)
        st.success(f"A região com maior média é {melhor.nome} ({br(melhor.media)}%). "
                   f"{len(acima)} dos {len(melhor.estados)} estados dela estão acima da média do Brasil: "
                   f"{', '.join(acima) or 'nenhum'}.")

    def mapas(self):
        modo = st.radio("Colorir por", ["Região", "Estado"], horizontal=True)
        if modo == "Região":
            fig = self.mapa.por_regiao(self.base.regioes)
            st.caption("Cada região recebe a cor da média simples dos seus estados. Quanto mais escuro, maior.")
        else:
            opcao = st.selectbox("Indicador", list(NOMES), format_func=NOMES.get)
            valores = dict(zip(self.tabela["sigla"], self.tabela[opcao]))
            fig = self.mapa.por_estado(valores, NOMES[opcao])
            st.caption("Quanto mais escuro, maior o valor. Cinza: sem dado.")
        st.plotly_chart(fig, width="stretch")
        st.caption("O Distrito Federal não está na base original de cursos técnicos, "
                   "por isso não entra nas médias nem no ranking.")

    def analise(self):
        st.subheader("Correlação entre os indicadores")
        metodo = st.radio("Método", ["pearson", "spearman"], horizontal=True, format_func=str.title)
        matriz = AnalisadorCorrelacao(self.tabela).matriz(metodo).rename(index=NOMES, columns=NOMES)
        st.plotly_chart(self.grafico.correlacao(matriz), width="stretch")
        st.caption("Vai de -1 a 1. Perto de 0 indica pouca relação. Correlação não significa causa.")

        sem_pi = st.checkbox("Retirar o Piauí (valor muito fora do padrão)")
        tabela = self.tabela[self.tabela["sigla"] != "PI"] if sem_pi else self.tabela

        x = st.selectbox("Comparar o percentual em curso técnico com", ["ideb", "renda"], format_func=NOMES.get)
        r = tabela[x].corr(tabela["percentual_tecnico"])
        st.plotly_chart(self.grafico.dispersao(tabela, x, "percentual_tecnico", NOMES[x],
                                               NOMES["percentual_tecnico"]), width="stretch")
        st.write(f"Correlação de Pearson: **{br(r, 2)}** ({len(tabela)} estados).")

        st.subheader("Modelo: regressão linear múltipla")
        modelo = ModeloRegressao(tabela, ["ideb", "renda"], "percentual_tecnico")
        c1, c2 = st.columns(2)
        c1.metric("R² no ajuste", br(modelo.r2, 2))
        c2.metric("R² na validação cruzada", br(modelo.r2_validacao, 2))
        if modelo.r2_validacao <= 0.1:
            st.warning("Ideb e renda quase não ajudam a prever o percentual em curso técnico: na validação, "
                       "o modelo não é claramente melhor do que usar a média. Outros fatores, como políticas "
                       "estaduais, precisariam ser investigados.")
        coef = modelo.coeficientes()
        st.write(f"Coeficientes: cada ponto de Ideb corresponde a {br(coef['ideb'])} ponto percentual; "
                 f"cada R$ 1.000 de renda, a {br(coef['renda'] * 1000)}.")
        st.caption("Diferença positiva: o estado tem mais alunos no técnico do que o modelo esperaria.")
        st.dataframe(modelo.previsoes().sort_values("diferença", ascending=False).round(1),
                     hide_index=True, width="stretch")

    def arquivo(self):
        st.subheader("Envie uma planilha ou um documento de texto")
        enviado = st.file_uploader("CSV, TSV, XLSX ou TXT", type=["csv", "tsv", "xlsx", "txt"])
        exemplos = Path(__file__).parent / "exemplos"
        st.caption(f"Há arquivos para testar na pasta '{exemplos.name}' do projeto.")
        if not enviado:
            return
        try:
            leitor = LeitorArquivo.criar(enviado.name, enviado.getvalue())
            tabelas = leitor.ler()
            if not tabelas:
                self._documento(getattr(leitor, "texto", ""))
                return
            aba = st.selectbox("Aba", list(tabelas)) if len(tabelas) > 1 else next(iter(tabelas))
            self._planilha(tabelas[aba])
        except Exception as erro:  # arquivo do usuário: mostrar o motivo em vez de quebrar
            st.error(f"Não consegui analisar este arquivo: {erro}")

    def _documento(self, texto: str):
        analise = AnalisadorTexto(texto)
        if not analise.palavras:
            st.warning("O arquivo não tem texto para analisar.")
            return
        for coluna, (nome, valor) in zip(st.columns(3), analise.resumo().items()):
            coluna.metric(nome, valor)
        frequentes = analise.mais_frequentes()
        if len(frequentes):
            st.plotly_chart(self.grafico.barras(frequentes, "palavra", "ocorrências"), width="stretch")
        with st.expander("Ver o texto"):
            st.text(texto[:20000])

    def _planilha(self, tabela):
        tabela.columns = [str(c) for c in tabela.columns]
        st.write(f"**{len(tabela)} linhas e {tabela.shape[1]} colunas.**")
        st.dataframe(tabela, hide_index=True, width="stretch")
        st.write(f"Células vazias: {int(tabela.isna().sum().sum())}. "
                 f"Linhas repetidas: {int(tabela.duplicated().sum())}.")
        numericas = list(tabela.select_dtypes("number").columns)
        if not numericas:
            st.info("Não há colunas numéricas para gerar gráficos.")
            return
        st.markdown("**Estatísticas**")
        st.dataframe(tabela[numericas].describe().round(2), width="stretch")

        coluna_uf = next((c for c in tabela.columns if not tabela[c].dropna().empty
                          and tabela[c].dropna().astype(str).str.strip().str.upper().isin(SIGLAS).all()), None)
        valor = st.selectbox("Coluna para o gráfico", numericas)
        rotulos = [c for c in tabela.columns if c != valor]
        if rotulos:
            rotulo = st.selectbox("Nomes das barras", rotulos,
                                  index=rotulos.index(coluna_uf) if coluna_uf in rotulos else 0)
            resumo = (tabela.groupby(rotulo, as_index=False)[valor].mean()
                      .sort_values(valor, ascending=False).head(30))
            st.caption("Média por categoria, até 30 maiores.")
            st.plotly_chart(self.grafico.barras(resumo, rotulo, valor), width="stretch")

        if coluna_uf:
            siglas = tabela[coluna_uf].astype(str).str.strip().str.upper()
            valores = tabela.groupby(siglas)[valor].mean().dropna().to_dict()
            if valores:
                st.markdown("**Mapa do seu arquivo** (média por estado)")
                st.plotly_chart(self.mapa.por_estado(valores, valor), width="stretch")

        if len(numericas) > 1:
            st.markdown("**Correlação entre as colunas numéricas**")
            st.plotly_chart(self.grafico.correlacao(AnalisadorCorrelacao(tabela).matriz()), width="stretch")

    def sobre(self):
        st.subheader("De onde vêm os dados")
        st.dataframe(self.base.fontes, hide_index=True, width="stretch",
                     column_config={"url": st.column_config.LinkColumn("link")})
        st.subheader("Modelos usados")
        st.markdown("- Correlação de Pearson e de Spearman (pandas)\n"
                    "- Regressão linear múltipla com validação cruzada leave-one-out (scikit-learn)")
        st.subheader("Limitações")
        st.markdown("- São 26 estados (DF ausente na base original), uma amostra pequena.\n"
                    "- Os anos são diferentes: Ideb de 2023; cursos técnicos e renda de 2024.\n"
                    "- O Ideb é da rede estadual; o percentual técnico é da rede pública.\n"
                    "- As médias regionais não consideram o número de alunos de cada estado.")
        st.subheader("Diagrama de classes")
        st.image(str(Path(__file__).parent / "diagrama_classes.png"))


if __name__ == "__main__":
    st.set_page_config(page_title="Alunos do Ensino Médio em Cursos Técnicos", page_icon="📊", layout="wide")
    Aplicacao().executar()
