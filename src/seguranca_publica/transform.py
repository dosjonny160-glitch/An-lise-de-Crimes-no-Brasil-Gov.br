"""Padronização defensiva dos arquivos anuais BancoVDE."""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from numbers import Real
from typing import Any

import pandas as pd

UF_MAP = {
    "AC": ("Acre", "Norte", "12"),
    "AL": ("Alagoas", "Nordeste", "27"),
    "AP": ("Amapá", "Norte", "16"),
    "AM": ("Amazonas", "Norte", "13"),
    "BA": ("Bahia", "Nordeste", "29"),
    "CE": ("Ceará", "Nordeste", "23"),
    "DF": ("Distrito Federal", "Centro-Oeste", "53"),
    "ES": ("Espírito Santo", "Sudeste", "32"),
    "GO": ("Goiás", "Centro-Oeste", "52"),
    "MA": ("Maranhão", "Nordeste", "21"),
    "MT": ("Mato Grosso", "Centro-Oeste", "51"),
    "MS": ("Mato Grosso do Sul", "Centro-Oeste", "50"),
    "MG": ("Minas Gerais", "Sudeste", "31"),
    "PA": ("Pará", "Norte", "15"),
    "PB": ("Paraíba", "Nordeste", "25"),
    "PR": ("Paraná", "Sul", "41"),
    "PE": ("Pernambuco", "Nordeste", "26"),
    "PI": ("Piauí", "Nordeste", "22"),
    "RJ": ("Rio de Janeiro", "Sudeste", "33"),
    "RN": ("Rio Grande do Norte", "Nordeste", "24"),
    "RS": ("Rio Grande do Sul", "Sul", "43"),
    "RO": ("Rondônia", "Norte", "11"),
    "RR": ("Roraima", "Norte", "14"),
    "SC": ("Santa Catarina", "Sul", "42"),
    "SP": ("São Paulo", "Sudeste", "35"),
    "SE": ("Sergipe", "Nordeste", "28"),
    "TO": ("Tocantins", "Norte", "17"),
}
UF_BY_NAME = {
    re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()): sigla
    for sigla, (nome, _, _) in UF_MAP.items()
}
UF_BY_CODE = {codigo: sigla for sigla, (_, _, codigo) in UF_MAP.items()}

COLUMN_ALIASES = {
    "uf": ["uf", "sigla_uf", "estado", "unidade_federativa", "unidade_da_federacao"],
    "municipio": ["municipio", "nome_municipio", "cidade"],
    "indicador": ["evento", "indicador", "natureza", "tipo_evento"],
    "data_referencia": ["mes", "mes_referencia", "data_referencia", "periodo", "competencia", "ano_mes"],
    "abrangencia": ["abrangencia", "tipo_abrangencia", "esfera"],
    "total_ocorrencias": ["total", "total_ocorrencias", "ocorrencias", "n_ocorrencias"],
    "total_vitimas": ["total_vitima", "total_vitimas", "vitimas", "n_vitimas"],
    "vitimas_feminino": ["fem", "feminino", "vitimas_feminino"],
    "vitimas_masculino": ["masc", "masculino", "vitimas_masculino"],
    "vitimas_nao_informado": ["ni", "nao_informado", "vitimas_nao_informado"],
    "agente": ["agente", "tipo_agente"],
    "arma": ["arma", "tipo_arma"],
    "faixa": ["faixa", "faixa_etaria"],
}
OUTPUT_COLUMNS = [
    "data_referencia",
    "ano",
    "mes",
    "uf",
    "unidade_federativa",
    "regiao",
    "municipio",
    "indicador",
    "abrangencia",
    "agente",
    "arma",
    "faixa",
    "total_ocorrencias",
    "total_vitimas",
    "vitimas_feminino",
    "vitimas_masculino",
    "vitimas_nao_informado",
    "arquivo_origem",
    "aba_origem",
]


def normalizar_nome(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def encontrar_coluna(df: pd.DataFrame, aliases: list[str], obrigatoria: bool = False) -> str | None:
    mapa = {normalizar_nome(col): str(col) for col in df.columns}
    for alias in aliases:
        encontrada = mapa.get(normalizar_nome(alias))
        if encontrada is not None:
            return encontrada
    if obrigatoria:
        raise ValueError(
            f"Campo obrigatório não localizado. Aliases aceitos: {aliases}. "
            f"Colunas disponíveis: {list(df.columns)}"
        )
    return None


def normalizar_uf(valor: object) -> str:
    if pd.isna(valor):
        return "Não informada"
    texto = str(valor).strip().upper()
    if re.fullmatch(r"\d+\.0", texto):
        texto = texto[:-2]
    if texto in UF_MAP:
        return texto
    if re.fullmatch(r"\d{1,2}", texto):
        texto = texto.zfill(2)
    if re.fullmatch(r"\d{2}", texto):
        return UF_BY_CODE.get(texto, "Não informada")
    sem_acento = normalizar_nome(valor)
    return UF_BY_NAME.get(sem_acento, "Não informada")


def parsear_mes(valor: object) -> pd.Timestamp | pd.NaT:
    if pd.isna(valor):
        return pd.NaT
    if isinstance(valor, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(valor).to_period("M").to_timestamp()

    # Algumas planilhas entregam datas como serial numérico do Excel.
    if isinstance(valor, Real) and not isinstance(valor, bool):
        numero = float(valor)
        if numero.is_integer() and 20000 <= numero <= 80000:
            data_excel = pd.Timestamp("1899-12-30") + pd.to_timedelta(int(numero), unit="D")
            return data_excel.to_period("M").to_timestamp()

    texto = str(valor).strip()
    if not texto:
        return pd.NaT

    if re.fullmatch(r"\d{6}", texto):
        ano, mes = int(texto[:4]), int(texto[4:])
        if 1 <= mes <= 12:
            return pd.Timestamp(year=ano, month=mes, day=1)
    if re.fullmatch(r"\d{4}[-/]\d{1,2}", texto):
        ano, mes = re.split(r"[-/]", texto)
        if 1 <= int(mes) <= 12:
            return pd.Timestamp(year=int(ano), month=int(mes), day=1)
    if re.fullmatch(r"\d{1,2}[-/]\d{4}", texto):
        mes, ano = re.split(r"[-/]", texto)
        if 1 <= int(mes) <= 12:
            return pd.Timestamp(year=int(ano), month=int(mes), day=1)

    if re.fullmatch(r"\d{4,5}(?:\.0+)?", texto):
        numero = float(texto)
        if numero.is_integer() and 20000 <= numero <= 80000:
            return (pd.Timestamp("1899-12-30") + pd.to_timedelta(int(numero), unit="D")).to_period("M").to_timestamp()
    data = pd.to_datetime(texto, errors="coerce", dayfirst=True)
    if pd.isna(data):
        return pd.NaT
    return pd.Timestamp(data).to_period("M").to_timestamp()


def _quantidade(serie: pd.Series | None, tamanho: int) -> pd.Series:
    if serie is None:
        return pd.Series([pd.NA] * tamanho, dtype="Float64")
    texto = serie.astype("string").str.strip()
    tokens_ausentes = {
        "", "-", "—", "...", "x", "n/a", "na", "ni", "n.i.",
        "não informado", "nao informado", "sem informação", "sem informacao",
    }
    ausentes = serie.isna() | texto.str.casefold().isin(tokens_ausentes)
    texto = texto.str.replace(r"\.(?=\d{3}(?:\D|$))", "", regex=True)
    texto = texto.str.replace(",", ".", regex=False)
    numero = pd.to_numeric(texto, errors="coerce").astype("Float64")

    invalidos = ~ausentes & numero.isna()
    if invalidos.any():
        exemplos = serie.loc[invalidos].astype(str).head(5).tolist()
        raise ValueError(
            f"Campo de contagem contém valores não numéricos: {exemplos}"
        )
    numero = numero.mask(ausentes, pd.NA)
    if numero.isin([float("inf"), float("-inf")]).any():
        raise ValueError("Campos de contagem não podem conter valores infinitos.")
    if (numero.dropna() < 0).any():
        raise ValueError("Campos de contagem não podem conter valores negativos.")
    fracionarios = numero.dropna() % 1 != 0
    if fracionarios.any():
        raise ValueError("Campos de contagem contêm valores fracionários; revise a origem.")
    return numero


def padronizar_planilha(
    raw: pd.DataFrame,
    arquivo_origem: str = "",
    aba_origem: str = "",
) -> pd.DataFrame:
    """Normaliza cabeçalhos conhecidos sem presumir campos inexistentes."""
    if raw.empty:
        raise ValueError(f"Aba vazia: {arquivo_origem} / {aba_origem}")

    colunas = {
        nome: encontrar_coluna(
            raw,
            aliases,
            obrigatoria=nome in {"uf", "indicador", "data_referencia"},
        )
        for nome, aliases in COLUMN_ALIASES.items()
    }
    if not colunas["total_ocorrencias"] and not colunas["total_vitimas"]:
        raise ValueError(
            "Não há coluna de ocorrências nem de vítimas. "
            f"Colunas disponíveis: {list(raw.columns)}"
        )

    n = len(raw)
    resultado = pd.DataFrame()
    resultado["data_referencia"] = raw[colunas["data_referencia"]].map(parsear_mes)
    invalidas = resultado["data_referencia"].isna()
    if invalidas.any():
        exemplos = raw.loc[invalidas, colunas["data_referencia"]].head(5).tolist()
        raise ValueError(
            f"{int(invalidas.sum())} linhas com mês/referência inválida; exemplos: {exemplos}"
        )
    resultado["uf"] = raw[colunas["uf"]].map(normalizar_uf)
    resultado["indicador"] = raw[colunas["indicador"]].astype("string").str.strip()
    indicador_invalido = resultado["indicador"].isna() | resultado["indicador"].str.len().eq(0)
    if indicador_invalido.any():
        raise ValueError(
            f"{int(indicador_invalido.sum())} linhas sem nome de indicador; a aba precisa ser revisada."
        )
    for nome in [
        "municipio", "abrangencia", "agente", "arma", "faixa"
    ]:
        col = colunas[nome]
        resultado[nome] = (
            raw[col].astype("string").str.strip()
            if col is not None
            else pd.Series([pd.NA] * n, dtype="string")
        )

    resultado["total_ocorrencias"] = _quantidade(
        raw[colunas["total_ocorrencias"]] if colunas["total_ocorrencias"] else None, n
    )
    resultado["total_vitimas"] = _quantidade(
        raw[colunas["total_vitimas"]] if colunas["total_vitimas"] else None, n
    )
    for nome in ["vitimas_feminino", "vitimas_masculino", "vitimas_nao_informado"]:
        col = colunas[nome]
        resultado[nome] = _quantidade(raw[col] if col is not None else None, n)

    resultado = resultado.copy()
    resultado["ano"] = resultado["data_referencia"].dt.year.astype("Int64")
    resultado["mes"] = resultado["data_referencia"].dt.month.astype("Int64")
    resultado["unidade_federativa"] = resultado["uf"].map(
        {sigla: info[0] for sigla, info in UF_MAP.items()}
    ).fillna("Não informada")
    resultado["regiao"] = resultado["uf"].map(
        {sigla: info[1] for sigla, info in UF_MAP.items()}
    ).fillna("Não classificada")
    resultado["arquivo_origem"] = arquivo_origem
    resultado["aba_origem"] = aba_origem
    resultado["uf"] = resultado["uf"].astype("string")

    resultado = resultado[OUTPUT_COLUMNS]
    if resultado.empty:
        raise ValueError(
            f"Nenhuma linha válida após padronização: {arquivo_origem} / {aba_origem}"
        )
    return resultado.reset_index(drop=True)


def detectar_cabecalho(raw: pd.DataFrame, max_linhas: int = 20) -> int | None:
    """Localiza linha de cabeçalho pelas colunas essenciais, sem supor linha fixa."""
    essenciais = [
        {normalizar_nome(x) for x in COLUMN_ALIASES["uf"]},
        {normalizar_nome(x) for x in COLUMN_ALIASES["indicador"]},
        {normalizar_nome(x) for x in COLUMN_ALIASES["data_referencia"]},
    ]
    for indice in range(min(max_linhas, len(raw))):
        valores = {normalizar_nome(x) for x in raw.iloc[indice].dropna().tolist()}
        if all(valores.intersection(grupo) for grupo in essenciais):
            return indice
    return None


def resumo_colunas(raw: pd.DataFrame, max_linhas: int = 5) -> dict[str, Any]:
    return {
        "shape": [int(raw.shape[0]), int(raw.shape[1])],
        "amostra_inicial": raw.head(max_linhas).fillna("").astype(str).values.tolist(),
    }
