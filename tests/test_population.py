import importlib.util
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "03_coletar_populacao_ibge.py"
SPEC = importlib.util.spec_from_file_location("coletar_populacao_ibge", SCRIPT_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_parsear_resposta_sidra_reconhece_colunas_por_rotulo():
    payload = [
        {
            "NC": "Nível Territorial (Código)",
            "NN": "Nível Territorial",
            "D1C": "Unidade da Federação (Código)",
            "D1N": "Unidade da Federação",
            "D2C": "Ano (Código)",
            "D2N": "Ano",
            "V": "Valor",
        },
        {
            "NC": "3",
            "NN": "Unidade da Federação",
            "D1C": "23",
            "D1N": "Ceará",
            "D2C": "2024",
            "D2N": "2024",
            "V": "9.233.656",
        },
    ]
    result = MODULE.parsear_resposta_sidra(payload)
    assert result.loc[0, "uf"] == "CE"
    assert result.loc[0, "ano"] == 2024
    assert result.loc[0, "populacao"] == 9233656


def test_parsear_resposta_sidra_falha_quando_nao_localiza_codigo_uf():
    payload = [
        {"A": "Ano (Código)", "B": "Valor"},
        {"A": "2024", "B": "1000"},
    ]
    try:
        MODULE.parsear_resposta_sidra(payload)
    except ValueError as exc:
        assert "código UF" in str(exc)
    else:
        raise AssertionError("A ausência de UF deveria ser rejeitada.")
