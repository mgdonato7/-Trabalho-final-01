"""Análise estatística: correlação e regressão linear (scikit-learn)."""
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict


class AnalisadorCorrelacao:
    def __init__(self, tabela: pd.DataFrame):
        self.tabela = tabela.select_dtypes("number")

    def matriz(self, metodo: str = "pearson") -> pd.DataFrame:
        return self.tabela.corr(method=metodo)


class ModeloRegressao:
    """Prevê o percentual em curso técnico a partir de outros indicadores."""

    def __init__(self, tabela: pd.DataFrame, entradas: list[str], alvo: str):
        dados = tabela.dropna(subset=entradas + [alvo])
        self.siglas = dados["sigla"].tolist()
        self.x, self.y = dados[entradas], dados[alvo]
        self.entradas = entradas
        self.modelo = LinearRegression().fit(self.x, self.y)

    @property
    def r2(self) -> float:
        return self.modelo.score(self.x, self.y)

    @property
    def r2_validacao(self) -> float:
        """R² com validação cruzada leave-one-out (cada estado previsto sem ele)."""
        previsto = cross_val_predict(LinearRegression(), self.x, self.y, cv=LeaveOneOut())
        return 1 - ((self.y - previsto) ** 2).sum() / ((self.y - self.y.mean()) ** 2).sum()

    def coeficientes(self) -> dict[str, float]:
        return dict(zip(self.entradas, self.modelo.coef_))

    def previsoes(self) -> pd.DataFrame:
        previsto = self.modelo.predict(self.x)
        return pd.DataFrame({"sigla": self.siglas, "real": self.y.values,
                             "previsto": previsto, "diferença": self.y.values - previsto})
