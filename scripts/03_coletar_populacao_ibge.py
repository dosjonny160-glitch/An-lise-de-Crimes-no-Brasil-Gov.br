#!/usr/bin/env python3
"""Coleta estimativas oficiais de população por UF na API SIDRA/IBGE."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seguranca_publica.transform import UF_BY_CODE, UF_MAP  # noqa: E402

SIDRA_URL = (
    "https://apisidra.ibge.gov.br/values/t/6579/n3/all/v/9324/"
    "p/2019|2020|2021|2024"
)
ANOS_DISPONIVEIS = (2019, 2020, 2021, 2024)
FONTE = "IBGE — SIDRA, tabela 6579, variável 9324"
EXPECTED_ROWS = len(UF_BY_CODE) * len(ANOS_DISPONIVEIS)


def criar_sessao() -> requests.Session:
    """Cria sessão HTTP com retentativas limitadas para falhas transitórias."""
    retry = Retry(
        total=5,
        connect=5,
        read=3,
        status=5,
        backoff_factor=2,
        status_forcelist=(403, 408, 425, 429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _parse_population(value: object) -> int:
    text = str(value).strip()
    if not text or text in {"-", "…", "..."}:
        raise ValueError(f"População ausente na resposta SIDRA: {value!r}")
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    number = float(text)
    if not math.isfinite(number) or number <= 0 or not number.is_integer():
        raise ValueError(f"Valor populacional inválido: {value!r}")
    return int(number)


def parsear_resposta_sidra(payload: Any) -> pd.DataFrame:
    """Converte resposta SIDRA e exige cobertura completa das UFs/anos configurados."""
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[0], dict):
        raise ValueError("API SIDRA não retornou cabeçalho e linhas no formato esperado.")

    frame = pd.DataFrame(payload[1:])
    required = {"D1C", "D1N", "D3C", "V"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Resposta SIDRA sem campos obrigatórios: {sorted(missing)}")

    result = pd.DataFrame({
        "codigo_uf_ibge": frame["D1C"].astype("string").str.strip().str.replace(r"\\.0$", "", regex=True).str.zfill(2),
        "nome_uf": frame["D1N"].astype("string").str.strip(),
        "ano": pd.to_numeric(frame["D3C"], errors="coerce"),
        "populacao": frame["V"].map(_parse_population),
    })
    result["uf"] = result["codigo_uf_ibge"].map(UF_BY_CODE)
    if result[["ano", "uf", "nome_uf"]].isna().any().any():
        raise ValueError("SIDRA retornou código de UF, nome ou ano não reconhecido.")
    if not result["ano"].mod(1).eq(0).all():
        raise ValueError("SIDRA retornou ano de referência não inteiro.")
    result["ano"] = result["ano"].astype("int16")
    result["populacao"] = result["populacao"].astype("int64")

    unexpected_years = sorted(set(result["ano"]) - set(ANOS_DISPONIVEIS))
    if unexpected_years:
        raise ValueError(f"SIDRA retornou anos fora do escopo: {unexpected_years}")
    if result.duplicated(["ano", "uf"]).any():
        duplicated = result.loc[
            result.duplicated(["ano", "uf"], keep=False), ["ano", "uf"]
        ]
        raise ValueError(
            "SIDRA retornou chaves ano/UF duplicadas: "
            f"{duplicated.to_dict('records')[:10]}"
        )

    expected_keys = {
        (year, uf)
        for year in ANOS_DISPONIVEIS
        for uf in UF_MAP
    }
    returned_keys = set(zip(result["ano"], result["uf"]))
    missing_keys = sorted(expected_keys - returned_keys)
    extra_keys = sorted(returned_keys - expected_keys)
    if len(result) != EXPECTED_ROWS or missing_keys or extra_keys:
        raise ValueError(
            "Cobertura populacional incompleta ou inesperada. "
            f"Linhas={len(result)} (esperado {EXPECTED_ROWS}); "
            f"chaves ausentes={missing_keys[:10]}; extras={extra_keys[:10]}."
        )

    expected_names = {sigla: values[0] for sigla, values in UF_MAP.items()}
    wrong_names = result.loc[
        result.apply(lambda row: row["nome_uf"] != expected_names[row["uf"]], axis=1)
    ]
    if not wrong_names.empty:
        raise ValueError(
            "Nomes de UF divergentes dos códigos IBGE: "
            f"{wrong_names[['uf', 'nome_uf']].head(5).to_dict('records')}"
        )

    result["fonte"] = FONTE
    return result[
        ["ano", "uf", "nome_uf", "populacao", "fonte"]
    ].sort_values(["ano", "uf"]).reset_index(drop=True)


def coletar_populacao(timeout: int = 120, session: requests.Session | None = None) -> pd.DataFrame:
    """Consulta o IBGE; falhas persistentes não geram estimativas substitutas."""
    client = session or criar_sessao()
    headers = {
        "User-Agent": "analise-sinesp-publica/1.0 (coleta de dados abertos)",
        "Accept": "application/json",
        "Referer": "https://sidra.ibge.gov.br/",
    }
    response = client.get(SIDRA_URL, timeout=timeout, headers=headers)
    response.raise_for_status()
    return parsear_resposta_sidra(response.json())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def salvar_populacao(destination: Path, data: pd.DataFrame) -> dict:
    """Grava tabela e manifesto por substituição atômica."""
    destination.mkdir(parents=True, exist_ok=True)
    csv_path = destination / "populacao_uf_ano.csv"
    manifest_path = destination / "manifesto_populacao.json"
    csv_tmp = csv_path.with_suffix(".csv.tmp")
    manifest_tmp = manifest_path.with_suffix(".json.tmp")

    data.to_csv(csv_tmp, index=False, encoding="utf-8")
    manifest = {
        "fonte": FONTE,
        "url_api": SIDRA_URL,
        "tabela": "6579",
        "variavel": "9324",
        "anos": list(ANOS_DISPONIVEIS),
        "linhas": int(len(data)),
        "unidades_federativas": int(data["uf"].nunique()),
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "arquivo": csv_path.name,
        "sha256": sha256_file(csv_tmp),
        "nota_metodologica": (
            "Somente os anos configurados com cobertura completa das 27 UFs são publicados. "
            "Anos sem cobertura não são interpolados nem estimados."
        ),
    }
    manifest_tmp.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    csv_tmp.replace(csv_path)
    manifest_tmp.replace(manifest_path)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "reference",
        help="Pasta para salvar CSV de população e manifesto.",
    )
    args = parser.parse_args()
    data = coletar_populacao()
    manifest = salvar_populacao(args.output_dir, data)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
