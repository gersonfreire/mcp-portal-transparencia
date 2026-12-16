import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("conferir_catalogo", RAIZ / "scripts" / "conferir_catalogo.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


def _espec(caminhos):
    return {"paths": {c: {"get": {"parameters": [{"name": n, "required": r} for n, r in ps.items()]}}
                      for c, ps in caminhos.items()}}


def test_catalogo_atual_bate_com_ele_mesmo():
    catalogo = json.loads((RAIZ / "src" / "portal_transparencia_mcp" / "catalog.json").read_text(encoding="utf-8"))
    nosso = cc.ler_catalogo(catalogo)
    assert len(nosso) == 121
    assert cc.comparar(nosso, nosso)["iguais"]


def test_detecta_diferencas(tmp_path):
    oficial = cc.ler_espec(_espec({
        "/api-de-dados/a": {"x": True, "novo": False},
        "/api-de-dados/c": {},
        "/outra/coisa": {},
    }))
    nosso = {"/api-de-dados/a": {"x": False, "velho": False}, "/api-de-dados/b": {}}
    r = cc.comparar(oficial, nosso)
    assert r["novos"] == ["/api-de-dados/c"] and r["removidos"] == ["/api-de-dados/b"]
    assert r["alterados"] == [{"caminho": "/api-de-dados/a", "parametros_novos": ["novo"],
                               "parametros_removidos": ["velho"], "obrigatoriedade_mudou": ["x"]}]
    texto = cc.relatorio(r)
    assert "/api-de-dados/c" in texto and "obrigatoriedade mudou" in texto

    arq = tmp_path / "espec.json"
    arq.write_text(json.dumps(_espec({"/api-de-dados/c": {}})), encoding="utf-8")
    assert cc.main([str(arq), "--saida", str(tmp_path / "r.md")]) == 1
    assert (tmp_path / "r.md").exists()
    arq.write_text("{}", encoding="utf-8")
    assert cc.main([str(arq)]) == 2
