import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("resumo_api_real", RAIZ / "scripts" / "resumo_api_real.py")
resumo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(resumo)

JUNIT = """<?xml version="1.0"?>
<testsuites><testsuite name="pytest" tests="4" failures="1" errors="1" skipped="1" time="12.34">
<testcase classname="tests.test_api_real" name="test_ok"/>
<testcase classname="tests.test_api_real" name="test_falha"><failure message="x"/></testcase>
<testcase classname="tests.test_api_real" name="test_erro"><error message="y"/></testcase>
<testcase classname="tests.test_api_real" name="test_pulado"><skipped/></testcase>
</testsuite></testsuites>
"""


def test_resumo_conta_a_partir_do_junit(tmp_path):
    junit = tmp_path / "junit.xml"
    junit.write_text(JUNIT, encoding="utf-8")
    r = resumo.ler_junit(junit)
    assert r["total"] == 4 and r["passaram"] == 1 and r["falharam"] == 2 and r["pulados"] == 1
    texto = resumo.montar_resumo(r)
    assert "Testes executados: 4" in texto and "Duração: 12.3 s" in texto
    assert "test_falha" in texto and "impressao-falhas:" in texto


def test_impressao_so_muda_quando_o_conjunto_muda():
    a = resumo.impressao_digital(["t::a", "t::b"])
    assert a == resumo.impressao_digital(["t::b", "t::a"])
    assert a != resumo.impressao_digital(["t::a"])
    assert resumo.impressao_digital([]) == ""
