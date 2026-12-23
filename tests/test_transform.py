import pandas as pd
import pytest

from seguranca_publica.transform import (
    detectar_cabecalho,
    normalizar_uf,
    padronizar_planilha,
    parsear_mes,
)


def test_normalizar_uf_accepts_sigla_name_and_ibge_code():
    assert normalizar_uf("CE") == "CE"
    assert normalizar_uf("Ceará") == "CE"
    assert normalizar_uf("23") == "CE"
    assert normalizar_uf("estado inexistente") == "Não informada"


def test_parsear_mes_handles_common_formats():
    assert parsear_mes("2026-02") == pd.Timestamp("2026-02-01")
    assert parsear_mes("02/2026") == pd.Timestamp("2026-02-01")
    assert parsear_mes("202602") == pd.Timestamp("2026-02-01")
    assert parsear_mes("15/03/2025") == pd.Timestamp("2025-03-01")


def test_detectar_cabecalho_ignores_title_row():
    raw = pd.DataFrame(
        [
            ["Relatório de indicadores", None, None],
            ["UF", "Evento", "Mês"],
            ["CE", "Homicídio doloso", "01/2025"],
        ]
    )
    assert detectar_cabecalho(raw) == 1


def test_padronizar_planilha_keeps_occurrences_and_victims_separate():
    raw = pd.DataFrame(
        {
            "UF": ["CE", "SP"],
            "Município": ["Fortaleza", "São Paulo"],
            "Evento": ["Homicídio doloso", "Feminicídio"],
            "Mês": ["01/2025", "2025-02"],
            "Total": ["10", "4"],
            "Total_Vitima": ["11", "4"],
            "Abrangência": ["Estadual", "Estadual"],
        }
    )
    result = padronizar_planilha(raw, "BancoVDE 2025.xlsx", "Dados")
    assert result.loc[0, "total_ocorrencias"] == 10
    assert result.loc[0, "total_vitimas"] == 11
    assert result.loc[0, "uf"] == "CE"
    assert result.loc[1, "ano"] == 2025
    assert result.loc[1, "mes"] == 2


def test_padronizar_planilha_fails_without_month():
    raw = pd.DataFrame(
        {"UF": ["CE"], "Evento": ["Homicídio doloso"], "Total": [10]}
    )
    with pytest.raises(ValueError, match="Campo obrigatório"):
        padronizar_planilha(raw)


def test_normalizar_uf_accepts_excel_numeric_code():
    assert normalizar_uf(23.0) == "CE"


def test_padronizar_planilha_fails_explicitly_on_invalid_month():
    raw = pd.DataFrame(
        {
            "UF": ["CE"],
            "Evento": ["Homicídio doloso"],
            "Mês": ["não informado"],
            "Total": [10],
        }
    )
    with pytest.raises(ValueError, match="mês/referência inválida"):
        padronizar_planilha(raw)


def test_padronizar_planilha_rejeita_contagem_com_texto_invalido():
    raw = pd.DataFrame(
        {
            "UF": ["CE"],
            "Evento": ["Homicídio doloso"],
            "Mês": ["01/2025"],
            "Total": ["dez"],
        }
    )
    with pytest.raises(ValueError, match="valores não numéricos"):
        padronizar_planilha(raw)


def test_padronizar_planilha_trata_tokens_de_ausencia_sem_transformar_em_zero():
    raw = pd.DataFrame(
        {
            "UF": ["CE", "SP"],
            "Evento": ["Homicídio doloso", "Feminicídio"],
            "Mês": ["01/2025", "02/2025"],
            "Total": ["-", "4"],
        }
    )
    result = padronizar_planilha(raw)
    assert pd.isna(result.loc[0, "total_ocorrencias"])
    assert result.loc[1, "total_ocorrencias"] == 4


def test_parsear_mes_interpreta_serial_excel_inteiro_e_com_horario():
    serial = int((pd.Timestamp("2025-01-15") - pd.Timestamp("1899-12-30")).days)
    esperado = pd.Timestamp("2025-01-01")
    assert parsear_mes(serial) == esperado
    assert parsear_mes(float(serial) + 0.5) == esperado
    assert parsear_mes(f"{serial}.0") == esperado
    assert parsear_mes(f"{serial},5") == esperado
