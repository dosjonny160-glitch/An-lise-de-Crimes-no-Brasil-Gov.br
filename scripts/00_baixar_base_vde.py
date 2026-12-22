#!/usr/bin/env python3
"""Baixa a Base de Dados VDE do MJSP por recurso público do portal CKAN."""
from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

PACKAGE_ID = "210b9ae2-21fc-4986-89c6-2006eb4db247"
RESOURCE_ID = "e9d6cc2b-33f1-468d-ab09-9aa8303c2eba"
API_URL = f"https://dados.mj.gov.br/api/3/action/package_show?id={PACKAGE_ID}"
FALLBACK_URL = (
    "https://dados.mj.gov.br/dataset/210b9ae2-21fc-4986-89c6-2006eb4db247/"
    "resource/e9d6cc2b-33f1-468d-ab09-9aa8303c2eba/download/basededadosvde.zip"
)
ALLOWED_HOSTS = {"dados.mj.gov.br"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_url(timeout: int = 30) -> tuple[str, dict]:
    metadata: dict = {"api_metadata": API_URL, "api_consultada": False}
    try:
        response = requests.get(API_URL, timeout=timeout, headers={"User-Agent": "sinesp-vde-portfolio/1.0"})
        response.raise_for_status()
        payload = response.json()
        if payload.get("success"):
            dataset = payload["result"]
            resource = next(
                (item for item in dataset.get("resources", []) if item.get("id") == RESOURCE_ID),
                None,
            )
            if resource and urlparse(resource.get("url", "")).hostname in ALLOWED_HOSTS:
                metadata.update({
                    "api_consultada": True,
                    "dataset": dataset.get("title"),
                    "resource_id": RESOURCE_ID,
                    "licenca": dataset.get("license_title") or "Creative Commons Atribuição (CC BY)",
                })
                return resource["url"], metadata
    except (requests.RequestException, ValueError, KeyError):
        pass
    metadata.update({
        "dataset": "Base de Dados VDE — Sinesp / MJSP",
        "resource_id": RESOURCE_ID,
        "licenca": "Creative Commons Atribuição (CC BY), conforme metadados do recurso",
        "api_consultada": False,
        "fallback": "URL pública oficial do recurso CKAN",
    })
    return FALLBACK_URL, metadata


def download_and_extract(raw_dir: Path) -> dict:
    raw_dir.mkdir(parents=True, exist_ok=True)
    url, metadata = resolve_url()
    if urlparse(url).hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Domínio não autorizado para origem MJSP: {url}")
    zip_path = raw_dir / "basededadosvde.zip"
    temporary = zip_path.with_suffix(".zip.part")
    try:
        with requests.get(url, stream=True, timeout=(30, 240), headers={"User-Agent": "sinesp-vde-portfolio/1.0"}) as response:
            response.raise_for_status()
            if urlparse(response.url).hostname not in ALLOWED_HOSTS:
                raise ValueError("O redirecionamento saiu do domínio oficial do MJSP.")
            if "text/html" in response.headers.get("Content-Type", "").lower():
                raise ValueError("O MJSP retornou HTML em vez do arquivo ZIP.")
            size = 0
            with temporary.open("wb") as output:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        output.write(chunk)
                        size += len(chunk)
        if size < 10_000:
            raise ValueError(f"ZIP VDE inesperadamente pequeno: {size} bytes.")
        with zipfile.ZipFile(temporary) as archive:
            corrupt = archive.testzip()
            if corrupt:
                raise ValueError(f"ZIP VDE corrompido no membro {corrupt}.")
            members = [
                item for item in archive.infolist()
                if item.filename.lower().endswith(".xlsx") and not Path(item.filename).name.startswith("~$")
            ]
            if not members:
                raise ValueError("O pacote VDE não contém planilhas XLSX reconhecíveis.")
            extracted = []
            for item in members:
                target = (raw_dir / Path(item.filename).name).resolve()
                if raw_dir.resolve() not in target.parents:
                    raise ValueError(f"Caminho inseguro no ZIP: {item.filename}")
                with archive.open(item) as source, target.open("wb") as destination:
                    while block := source.read(1024 * 1024):
                        destination.write(block)
                extracted.append({"arquivo": target.name, "bytes": target.stat().st_size})
        temporary.replace(zip_path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    manifest = {
        "fonte": "Ministério da Justiça e Segurança Pública — Sinesp VDE",
        "url_origem": url,
        "metadata": metadata,
        "licenca": metadata.get("licenca"),
        "arquivo_zip": zip_path.name,
        "sha256_zip": sha256(zip_path),
        "planilhas_extraidas": extracted,
        "coletado_em_utc": datetime.now(timezone.utc).isoformat(),
        "observacao": "Base pública 2015–2026; a cobertura de cada indicador e UF depende da consolidação informada pelo MJSP.",
    }
    (raw_dir / "manifesto_mjsp.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    print(json.dumps(download_and_extract(args.raw_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
