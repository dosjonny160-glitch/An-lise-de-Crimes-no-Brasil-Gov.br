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


def coletar_populacao(timeout: int = 120) -> pd.DataFrame:
    resposta = requests.get(SIDRA_URL, timeout=timeout)
    resposta.raise_for_status()
    payload = resposta.json()
    if not isinstance(payload, list) or len(payload) < 2:
        raise ValueError("API SIDRA não retornou dados no formato esperado.")
    tabela = pd.DataFrame(payload[1:], columns=payload[0])

    # Os códigos geográficos e de período são lidos do metadado da própria resposta.
    required = {"D1C", "D1N", "D3C", "V"}
    if not required.issubset(tabela.columns):
        raise ValueError(
            "Esquema SIDRA diferente do esperado. "
            f"Campos necessários: {sorted(required)}; recebidos: {list(tabela.columns)}"
        )

    dados = tabela.rename(
        columns={
            "D1C": "codigo_uf_ibge",
            "D1N": "unidade_federativa_ibge",
            "D3C": "ano",
            "V": "populacao",
        }
    )
    dados["codigo_uf_ibge"] = (
        dados["codigo_uf_ibge"].astype("string").str.replace(r"\D", "", regex=True).str.zfill(2)
    )
    dados["ano"] = pd.to_numeric(dados["ano"], errors="coerce")
    dados["populacao"] = pd.to_numeric(
        dados["populacao"].astype("string").str.replace(r"\.", "", regex=True).str.replace(",", ".", regex=False),
        errors="coerce",
    )
    codigo_para_uf = {
        codigo: sigla for sigla, (_, _, codigo) in UF_MAP.items()
    }
    dados["uf"] = dados["codigo_uf_ibge"].map(codigo_para_uf)
    dados = dados.dropna(subset=["uf", "ano", "populacao"]).copy()
    dados["ano"] = dados["ano"].astype(int)
    dados["populacao"] = dados["populacao"].astype("int64")
    dados = dados[dados["populacao"] > 0]

    resultado = dados[
        ["ano", "uf", "unidade_federativa_ibge", "populacao"]
    ].rename(columns={"unidade_federativa_ibge": "unidade_federativa"})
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
