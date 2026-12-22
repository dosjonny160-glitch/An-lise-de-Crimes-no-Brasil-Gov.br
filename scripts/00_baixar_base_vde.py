#!/usr/bin/env python3
"""Baixa a planilha BancoVDE publicada no portal oficial do MJSP (Gov.br)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SOURCE_PAGE = (
    "https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/"
    "estatistica/download/dnsp-base-de-dados/"
)
DEFAULT_YEAR = 2026
ALLOWED_HOSTS = {"www.gov.br", "gov.br"}


def official_file_url(year: int) -> str:
    page = (
        SOURCE_PAGE
        + f"bancovde-{int(year)}.xlsx/@@download/file"
    )
    if not 2015 <= int(year) <= 2026:
        raise ValueError("Ano fora da faixa documentada do BancoVDE (2015–2026).")
    return page


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_and_extract(raw_dir: Path, year: int = DEFAULT_YEAR) -> dict:
    raw_dir.mkdir(parents=True, exist_ok=True)
    url = official_file_url(year)
    if urlparse(url).hostname not in ALLOWED_HOSTS:
        raise ValueError("A URL de origem deve pertencer ao domínio oficial Gov.br.")

    target = raw_dir / f"BancoVDE {int(year)}.xlsx"
    temporary = target.with_suffix(".part.xlsx")
    try:
        session = requests.Session()
        session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=8,
                    connect=8,
                    read=4,
                    backoff_factor=4,
                    status_forcelist=(429, 500, 502, 503, 504),
                    allowed_methods=frozenset({"GET"}),
                    respect_retry_after_header=True,
                )
            ),
        )
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
            "Referer": SOURCE_PAGE,
        }
        with session.get(
            url,
            stream=True,
            timeout=(45, 300),
            headers=headers,
        ) as response:
            response.raise_for_status()
            if urlparse(response.url).hostname not in ALLOWED_HOSTS:
                raise ValueError(
                    f"O redirecionamento saiu do domínio oficial Gov.br: {response.url}"
                )
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" in content_type:
                raise ValueError("O portal Gov.br retornou HTML em vez de uma planilha.")
            size = 0
            with temporary.open("wb") as output:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        output.write(chunk)
                        size += len(chunk)
        if size < 100_000:
            raise ValueError(f"Planilha BancoVDE inesperadamente pequena: {size} bytes.")
        import openpyxl

        if not openpyxl.load_workbook(temporary, read_only=True, data_only=True):
            raise ValueError("O arquivo baixado não é um XLSX legível.")
        temporary.replace(target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    manifest = {
        "fonte": "Ministério da Justiça e Segurança Pública — BancoVDE / Sinesp",
        "pagina_fonte": SOURCE_PAGE,
        "url_download": url,
        "licenca": "Creative Commons Atribuição (CC BY), conforme catálogo oficial do conjunto Sinesp",
        "ano_publicacao": int(year),
        "arquivo": target.name,
        "bytes": int(target.stat().st_size),
        "sha256": sha256(target),
        "coletado_em_utc": datetime.now(timezone.utc).isoformat(),
        "observacao": (
            "Planilha oficial BancoVDE; inclui indicadores e períodos conforme a publicação. "
            "A cobertura de cada indicador e UF depende da consolidação do MJSP."
        ),
    }
    (raw_dir / "manifesto_mjsp.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--year", type=int, default=DEFAULT_YEAR)
    args = parser.parse_args()
    print(
        json.dumps(
            download_and_extract(args.raw_dir, args.year),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
