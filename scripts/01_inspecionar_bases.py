#!/usr/bin/env python3
"""Inspeciona os arquivos anuais BancoVDE antes da transformação analítica."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seguranca_publica.transform import detectar_cabecalho, resumo_colunas  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
    return digest.hexdigest()


def inspecionar(pasta: Path, destino: Path) -> dict:
    arquivos = sorted(p for p in pasta.glob("*.xlsx") if not p.name.startswith("~$"))
    if not arquivos:
        raise FileNotFoundError(
            f"Nenhum arquivo .xlsx encontrado em {pasta}. "
            "Baixe os arquivos anuais BancoVDE do portal oficial do MJSP."
        )

    resultado = {"fonte": "MJSP — Sinesp VDE / BancoVDE", "arquivos": []}
    for arquivo in arquivos:
        item = {
            "arquivo": arquivo.name,
            "tamanho_bytes": arquivo.stat().st_size,
            "sha256": sha256(arquivo),
            "abas": [],
        }
        excel = pd.ExcelFile(arquivo)
        for aba in excel.sheet_names:
            raw = pd.read_excel(arquivo, sheet_name=aba, header=None, nrows=30, dtype=object)
            item["abas"].append(
                {
                    "nome": aba,
                    "cabecalho_candidato_linha_zero_based": detectar_cabecalho(raw),
                    **resumo_colunas(raw),
                }
            )
        resultado["arquivos"].append(item)

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    return resultado


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "inspecao_fontes.json",
    )
    args = parser.parse_args()
    resultado = inspecionar(args.raw_dir, args.output)
    for arquivo in resultado["arquivos"]:
        print(f"{arquivo['arquivo']} | SHA-256: {arquivo['sha256']}")
        for aba in arquivo["abas"]:
            print(
                f"  Aba: {aba['nome']} | cabeçalho candidato: "
                f"{aba['cabecalho_candidato_linha_zero_based']}"
            )
    print(f"Relatório de inspeção gravado em {args.output}")


if __name__ == "__main__":
    main()
