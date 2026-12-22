#!/usr/bin/env python3
"""Obtém população residente estimada por UF via API SIDRA do IBGE."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seguranca_publica.transform import UF_MAP  # noqa: E402

SIDRA_URL = "https://apisidra.ibge.gov.br/values/t/6579/n3/all/v/9324/p/last%2022"


def parsear_resposta_sidra(payload: list[dict]) -> pd.DataFrame:
    """Interpreta resposta SIDRA usando nomes de campos e validação territorial."""
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[0], dict):
        raise ValueError("API SIDRA não retornou dados tabulares no formato esperado.")

    cabecalho = payload[0]
    tabela = pd.DataFrame(payload[1:])
    if tabela.empty:
        raise ValueError("API SIDRA retornou uma tabela sem linhas.")

    codigos_uf = {info[2] for info in UF_MAP.values()}
    campos = {
        str(chave): "".join(
            ch for ch in str(rotulo).lower()
            if ch.isalnum()
        )
        for chave, rotulo in cabecalho.items()
    }

    uf_col = next(
        (
            chave for chave, rotulo in campos.items()
            if ("unidadedafederacao" in rotulo or rotulo in {"ufcodigo", "ufcod"})
            and "codigo" in rotulo
        ),
        None,
    )
    ano_col = next(
        (
            chave for chave, rotulo in campos.items()
            if "ano" in rotulo and "codigo" in rotulo
        ),
        None,
    )
    valor_col = next(
        (chave for chave, rotulo in campos.items() if rotulo in {"valor", "v"}),
        None,
    )

    # Fallback por conteúdo, usado somente quando o rótulo da API mudar.
    if uf_col is None:
        candidatos = []
        for coluna in tabela.columns:
            valores = set(
                tabela[coluna].dropna().astype(str).str.replace(r"\.0$", "", regex=True)
            )
            if valores and valores.issubset(codigos_uf) and len(valores) >= 20:
                candidatos.append(str(coluna))
        if len(candidatos) == 1:
            uf_col = candidatos[0]

    anos_validos = set(range(2000, 2100))
    if ano_col is None:
        candidatos = []
        for coluna in tabela.columns:
            valores = pd.to_numeric(tabela[coluna], errors="coerce").dropna()
            if len(valores) and set(valores.astype(int)).issubset(anos_validos):
                candidatos.append(str(coluna))
        if len(candidatos) == 1:
            ano_col = candidatos[0]

    if valor_col is None and "V" in tabela.columns:
        valor_col = "V"

    ausentes = [
        nome for nome, coluna in {
            "código UF": uf_col, "ano": ano_col, "valor populacional": valor_col
        }.items() if coluna is None
    ]
    if ausentes:
        raise ValueError(
            f"Não foi possível localizar campos SIDRA para {ausentes}. "
            f"Cabeçalhos da API: {cabecalho}"
        )

    resultado = pd.DataFrame()
    resultado["codigo_uf_ibge"] = (
        tabela[uf_col].astype("string").str.replace(r"\.0$", "", regex=True).str.zfill(2)
    )
    resultado["ano"] = pd.to_numeric(tabela[ano_col], errors="coerce")
    resultado["populacao"] = pd.to_numeric(
        tabela[valor_col].astype("string")
        .str.replace(r"\.", "", regex=True)
        .str.replace(",", ".", regex=False),
        errors="coerce",
    )
    codigo_para_uf = {codigo: sigla for sigla, (_, _, codigo) in UF_MAP.items()}
    resultado["uf"] = resultado["codigo_uf_ibge"].map(codigo_para_uf)
    resultado = resultado.dropna(subset=["uf", "ano", "populacao"]).copy()
    resultado["ano"] = resultado["ano"].astype(int)
    resultado["populacao"] = resultado["populacao"].astype("int64")
    resultado = resultado[resultado["populacao"] > 0]
    resultado["unidade_federativa"] = resultado["uf"].map(
        {sigla: info[0] for sigla, info in UF_MAP.items()}
    )
    return resultado[["ano", "uf", "unidade_federativa", "populacao"]]


def coletar_populacao(timeout: int = 120) -> pd.DataFrame:
    resposta = requests.get(SIDRA_URL, timeout=timeout)
    resposta.raise_for_status()
    resultado = parsear_resposta_sidra(resposta.json())
    resultado["fonte"] = "IBGE — SIDRA, tabela 6579, variável 9324"
    resultado["data_coleta_utc"] = datetime.now(timezone.utc).isoformat()

    if resultado.empty:
        raise ValueError("Nenhum registro de população por UF foi retornado.")
    if resultado.duplicated(["ano", "uf"]).any():
        raise ValueError("A API retornou mais de um registro por ano e UF.")
    if (resultado["populacao"] <= 0).any():
        raise ValueError("População precisa ser maior que zero.")
    cobertura = resultado.groupby("ano")["uf"].nunique()
    anos_incompletos = cobertura[cobertura != 27]
    if not anos_incompletos.empty:
        raise ValueError(
            "Cobertura populacional incompleta por ano: "
            f"{anos_incompletos.to_dict()}. A coleta não será aceita como completa."
        )
    return resultado.sort_values(["ano", "uf"]).reset_index(drop=True)

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "reference" / "populacao_uf_ano.csv",
    )
    args = parser.parse_args()
    resultado = coletar_populacao()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(args.output, index=False, encoding="utf-8")
    relatorio = {
        "linhas": int(len(resultado)),
        "anos_disponiveis": sorted(resultado["ano"].unique().tolist()),
        "ufs_por_ano": resultado.groupby("ano")["uf"].nunique().to_dict(),
        "fonte": "IBGE SIDRA, tabela 6579, variável 9324",
    }
    (args.output.parent / "relatorio_populacao.json").write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(json.dumps(relatorio, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
