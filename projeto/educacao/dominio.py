"""Classes que representam os dados do problema (estados, regiões e a base)."""
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"


@dataclass(frozen=True)
class Estado:
    sigla: str
    regiao: str
    percentual_tecnico: float
    ideb: float
    renda: float


@dataclass
class Regiao:
    nome: str
    estados: list[Estado]

    @property
    def media(self) -> float:
        """Média simples dos estados (sem ponderar pelo número de alunos)."""
        return sum(e.percentual_tecnico for e in self.estados) / len(self.estados)

    def acima_de(self, valor: float) -> list[str]:
        return [e.sigla for e in self.estados if e.percentual_tecnico > valor]


class BaseEducacional:
    """Carrega os arquivos CSV e monta os objetos Estado e Regiao."""

    MEDIA_BRASIL = 15.4  # Inep, Censo Escolar 2024

    def __init__(self, pasta: Path = PASTA_DADOS):
        tecnicos = pd.read_csv(pasta / "cursos_tecnicos.csv")
        indicadores = pd.read_csv(pasta / "indicadores.csv")
        tabela = tecnicos.merge(indicadores, on="sigla", how="left", validate="one_to_one")
        self.estados = [
            Estado(l.sigla, l.regiao, l.percentual_tecnico, l.ideb_2023, l.renda_per_capita_2024)
            for l in tabela.itertuples()
        ]
        self.fontes = pd.read_csv(pasta / "fontes.csv")

    @property
    def regioes(self) -> list[Regiao]:
        grupos: dict[str, list[Estado]] = {}
        for estado in self.estados:
            grupos.setdefault(estado.regiao, []).append(estado)
        return sorted((Regiao(n, e) for n, e in grupos.items()), key=lambda r: r.media, reverse=True)

    def ranking(self, n: int = 10) -> list[Estado]:
        return sorted(self.estados, key=lambda e: e.percentual_tecnico, reverse=True)[:n]

    def como_tabela(self) -> pd.DataFrame:
        return pd.DataFrame([vars(e) for e in self.estados])
