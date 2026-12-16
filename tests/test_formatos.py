import pytest

from portal_transparencia_mcp import formatos as fmt
from portal_transparencia_mcp.cliente import ErroPortal


def test_datas():
    assert fmt.data("2026-01-05") == "05/01/2026"
    assert fmt.data("5/1/2026") == "05/01/2026"
    assert fmt.data(None) is None
    with pytest.raises(ErroPortal):
        fmt.data("31/02/2026")
    with pytest.raises(ErroPortal):
        fmt.data("ontem")


def test_meses():
    assert fmt.mes_ano_int("2026-03") == 202603
    assert fmt.mes_ano_int("03/2026") == 202603
    assert fmt.mes_ano_int("202603") == 202603
    assert fmt.mes_barra_ano("2026-03") == "03/2026"
    with pytest.raises(ErroPortal):
        fmt.mes_ano_int("2026-13")


def test_documento():
    assert fmt.documento("12.345.678/0001-90") == "12345678000190"
    assert fmt.documento("123.456.789-09") == "12345678909"
    with pytest.raises(ErroPortal):
        fmt.documento("123")
