#!/usr/bin/env python3
"""Padroniza os arquivos anuais BancoVDE para importação no Power BI."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from seguranca_publica.transform import (  # noqa: E402
    OUTPUT_COLUMNS,
    detectar_cabecalho,
    padronizar_planilha,
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
    return digest.hexdigest()


def ler_aba(arquivo: Path, aba: str) -> pd.DataFrame:
    raw = pd.read_excel(arquivo, sheet_name=aba, header=None, dtype=object)
    header_row = detectar_cabecalho(raw)
    if header_row is None:
        raise LookupError("Nenhum cabeçalho compatível encontrado nas primeiras 20 linhas.")
    cabecalhos = raw.iloc[header_row].fillna("").astype(str).str.strip().tolist()
    dados = raw.iloc[header_row + 1 :].copy()
    dados.columns = cabecalhos
    dados = dados.dropna(how="all")
    return dados


def preparar(pasta: Path, saida: Path, permitir_parcial: bool = False) -> dict:
    arquivos = sorted(p for p in pasta.glob("*.xlsx") if not p.name.startswith("~$"))
    if not arquivos:
        raise FileNotFoundError(
            f"Nenhum .xlsx encontrado em {pasta}. Consulte o portal oficial do MJSP."
        )

    tabelas: list[pd.DataFrame] = []
    manifesto = {
        "fonte": "MJSP — Sinesp VDE / arquivos BancoVDE",
        "arquivos": [],
        "abas_ignoradas": [],
        "falhas": [],
    }
    for arquivo in arquivos:
        arquivo_info = {
            "nome": arquivo.name,
            "sha256": sha256(arquivo),
            "abas_processadas": [],
        }
        excel = pd.ExcelFile(arquivo)
        for aba in excel.sheet_names:
            try:
                dados = ler_aba(arquivo, aba)
            except LookupError as exc:
                manifesto["abas_ignoradas"].append(
                    {"arquivo": arquivo.name, "aba": aba, "motivo": str(exc)}
                )
                continue

            try:
                tratado = padronizar_planilha(dados, arquivo.name, aba)
            except Exception as exc:
                manifesto["falhas"].append(
                    {"arquivo": arquivo.name, "aba": aba, "erro": str(exc)}
                )
                continue

            tabelas.append(tratado)
            arquivo_info["abas_processadas"].append(
                {"nome": aba, "linhas": int(len(tratado))}
            )
        manifesto["arquivos"].append(arquivo_info)

    if not tabelas:
        manifesto_path = saida.parent / "relatorio_qualidade.json"
        manifesto_path.parent.mkdir(parents=True, exist_ok=True)
        manifesto_path.write_text(
            json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        raise ValueError(
            "Nenhuma aba foi transformada. Consulte reports/inspecao_fontes.json "
            "e data/processed/relatorio_qualidade.json para revisar o formato."
        )

    base = pd.concat(tabelas, ignore_index=True)
    chave = [
        "data_referencia",
        "uf",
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
    ]
    linhas_duplicadas = int(base.duplicated(chave, keep="first").sum())
    base = base.drop_duplicates(chave, keep="last").reset_index(drop=True)

    ufs = sorted(base["uf"].dropna().unique().tolist())
    anos = sorted(base["ano"].dropna().astype(int).unique().tolist())
    manifesto["qualidade"] = {
        "status": "parcial" if manifesto["falhas"] else "validado",
        "linhas_finais": int(len(base)),
        "linhas_duplicadas_exatas_removidas": linhas_duplicadas,
        "ufs_presentes": ufs,
        "quantidade_ufs": len(ufs),
        "anos_presentes": anos,
        "total_ocorrencias_disponivel": int(base["total_ocorrencias"].notna().sum()),
        "total_vitimas_disponivel": int(base["total_vitimas"].notna().sum()),
        "fonte_e_medida": (
            "Ocorrências e vítimas são mantidas em colunas diferentes; "
            "não devem ser somadas entre si."
        ),
    }

    saida.parent.mkdir(parents=True, exist_ok=True)
    base[OUTPUT_COLUMNS].to_csv(saida, index=False, encoding="utf-8")
    manifesto_path = saida.parent / "relatorio_qualidade.json"
    manifesto_path.write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    if manifesto["falhas"] and not permitir_parcial:
        raise RuntimeError(
            f"Transformação parcial: {len(manifesto['falhas'])} falha(s). "
            "O CSV foi gerado para diagnóstico, mas não deve ser publicado como completo. "
            "Revise o relatório e execute com --permitir-parcial somente após documentar a limitação."
        )
    return manifesto


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "processed" / "crimes_mensais.csv",
    )
    parser.add_argument(
        "--permitir-parcial",
        action="store_true",
        help="Permite terminar com abas não compatíveis, mantendo falhas no relatório.",
    )
    args = parser.parse_args()
    manifesto = preparar(args.raw_dir, args.output, args.permitir_parcial)
    print(json.dumps(manifesto["qualidade"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
