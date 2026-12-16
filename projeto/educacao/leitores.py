"""Leitura de arquivos enviados pelo usuário (CSV, Excel e TXT)."""
import csv
import io
import re
import unicodedata
from abc import ABC, abstractmethod
from collections import Counter

import pandas as pd

SIGLAS = {"AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA",
          "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"}


class LeitorArquivo(ABC):
    def __init__(self, nome: str, conteudo: bytes):
        self.nome, self.conteudo = nome, conteudo

    @abstractmethod
    def ler(self) -> dict[str, pd.DataFrame]:
        """Devolve {nome da aba: tabela}. Dicionário vazio se não houver tabela."""

    @staticmethod
    def criar(nome: str, conteudo: bytes) -> "LeitorArquivo":
        extensao = nome.lower().rsplit(".", 1)[-1]
        classes = {"csv": LeitorTexto, "tsv": LeitorTexto, "txt": LeitorTexto, "xlsx": LeitorExcel}
        if extensao not in classes:
            raise ValueError("Formato não suportado. Use CSV, TSV, TXT ou XLSX.")
        return classes[extensao](nome, conteudo)

    @staticmethod
    def converter_numeros(tabela: pd.DataFrame) -> pd.DataFrame:
        """Converte textos como '1.234,5' ou '12,3%' em números."""
        for coluna in tabela.columns:
            if pd.api.types.is_numeric_dtype(tabela[coluna]):
                continue
            texto = tabela[coluna].astype("string").str.strip().str.replace(r"^R\$\s*|\s*%$", "", regex=True)
            if texto.str.contains(",", na=False).any():
                texto = texto.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
            numeros = pd.to_numeric(texto, errors="coerce")
            if numeros.notna().sum() == tabela[coluna].notna().sum() > 0:
                tabela[coluna] = numeros.astype(float)
        return tabela


class LeitorExcel(LeitorArquivo):
    def ler(self):
        abas = pd.read_excel(io.BytesIO(self.conteudo), sheet_name=None)
        return {nome: self.converter_numeros(t) for nome, t in abas.items() if not t.empty}


class LeitorTexto(LeitorArquivo):
    """CSV e TXT. Um TXT sem estrutura de tabela é analisado como documento."""

    @property
    def texto(self) -> str:
        try:
            return self.conteudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            return self.conteudo.decode("latin-1")

    def _separador(self) -> str | None:
        linhas = [l for l in self.texto.splitlines() if l.strip()]
        if len(linhas) < 2:
            return None
        for sep in (";", "\t", "|", ","):
            tamanhos = [len(c) for c in csv.reader(linhas, delimiter=sep)]
            comum, vezes = Counter(tamanhos).most_common(1)[0]
            minimo = 1.0 if sep == "," else 0.9  # vírgula também aparece em frases
            if comum > 1 and vezes / len(tamanhos) >= minimo:
                return sep
        return None

    def ler(self):
        sep = self._separador()
        if sep is None:
            return {}
        primeira = next(l for l in self.texto.splitlines() if l.strip()).split(sep)
        sem_cabecalho = primeira[0].strip().upper() in SIGLAS
        tabela = pd.read_csv(io.StringIO(self.texto), sep=sep, header=None if sem_cabecalho else 0,
                             skipinitialspace=True)
        if sem_cabecalho:
            tabela.columns = (["sigla", "regiao", "percentual"] if tabela.shape[1] == 3
                              else [f"coluna_{i + 1}" for i in range(tabela.shape[1])])
        return {"dados": self.converter_numeros(tabela)}


class AnalisadorTexto:
    IGNORAR = set("a o as os um uma de do da dos das em no na nos nas e ou que para por com sem se ao aos "
                  "como mais mas é são foi ser está estão não sua seu suas seus também já entre sobre".split())

    def __init__(self, texto: str):
        self.texto = texto
        self.palavras = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", texto.lower()))

    def resumo(self) -> dict[str, int]:
        return {"Linhas": len(self.texto.splitlines()), "Palavras": len(self.palavras),
                "Palavras diferentes": len(set(self.palavras))}

    def mais_frequentes(self, n: int = 15) -> pd.DataFrame:
        contagem = Counter(p for p in self.palavras if p not in self.IGNORAR and len(p) > 2)
        return pd.DataFrame(contagem.most_common(n), columns=["palavra", "ocorrências"])
