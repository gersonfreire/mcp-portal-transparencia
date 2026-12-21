"""Gera catalog.json: lista oficial (lida em 21/12/2026) + resumos próprios e tipos da especificação."""
import json, re, sys
copy = json.load(open(sys.argv[1]))
official_lines = [l.rstrip("\n") for l in open(sys.argv[2]) if l.strip()]
out = sys.argv[3]

def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", s).strip()

types, descs = {}, {}
for p, ops in copy["paths"].items():
    for q in ops["get"].get("parameters", []):
        types.setdefault(q["name"], q.get("schema", {}).get("type", "string"))
        descs.setdefault(q["name"], clean(q.get("description")))
INT = {"codPCDP": "string", "numPCDP": "string", "dataResultadoCompra": "string", "tipoProduto": "integer",
       "anoFim": "integer", "codUG": "string"}
EXTRA_DESC = {
    "codPCDP": "Código da PCDP", "numPCDP": "Número da PCDP",
    "dataResultadoCompra": "Data do resultado da compra (DD/MM/AAAA)",
    "tipoProduto": "Tipo de produto (código)", "codUG": "Código da unidade gestora (SIAFI)",
    "anoInicio": "Ano inicial", "anoFim": "Ano final",
    "orgaoOrcamentario": "Órgão orçamentário (código SIAFI)", "categoriaEconomica": "Categoria econômica",
    "origem": "Origem da receita", "especie": "Espécie da receita", "detalhamento": "Detalhamento da receita",
}
OWN_SUMMARY = {
    "/api-de-dados/despesas/funcional-programatica/acoes": "Tabela de ações orçamentárias (código e nome) a partir de um ano",
    "/api-de-dados/despesas/funcional-programatica/funcoes": "Tabela de funções orçamentárias a partir de um ano",
    "/api-de-dados/despesas/funcional-programatica/listar": "Lista a classificação funcional-programática de um ano",
    "/api-de-dados/despesas/funcional-programatica/programas": "Tabela de programas orçamentários a partir de um ano",
    "/api-de-dados/despesas/funcional-programatica/subfuncoes": "Tabela de subfunções orçamentárias a partir de um ano",
    "/api-de-dados/novo-bolsa-familia-por-municipio": "Novo Bolsa Família: totais por município (mesAno AAAAMM, código IBGE)",
    "/api-de-dados/novo-bolsa-familia-sacado-beneficiario-por-municipio": "Novo Bolsa Família: beneficiários que sacaram, por município (descontinuada)",
    "/api-de-dados/novo-bolsa-familia-sacado-por-cpf-ou-nis": "Novo Bolsa Família: saques por CPF ou NIS (descontinuada)",
    "/api-de-dados/novo-bolsa-familia-sacado-por-nis": "Novo Bolsa Família: saques por NIS (descontinuada)",
    "/api-de-dados/despesas/transferencias": "Transferências da União por mês, órgão, tipo, UF ou município",
    "/api-de-dados/gas-do-povo-por-municipio": "Gás do Povo: totais por município (mesAno AAAAMM, código IBGE)",
    "/api-de-dados/gas-do-povo-por-cpf": "Gás do Povo: pagamentos por CPF",
    "/api-de-dados/gas-do-povo-beneficiario-por-municipio": "Gás do Povo: beneficiários por município",
    "/api-de-dados/pe-de-meia-por-municipio": "Pé-de-Meia: totais por município (mesAno AAAAMM, código IBGE)",
    "/api-de-dados/pe-de-meia-por-cpf-ou-nis": "Pé-de-Meia: pagamentos por CPF ou NIS",
    "/api-de-dados/pe-de-meia-beneficiario-por-municipio": "Pé-de-Meia: beneficiários por município",
    "/api-de-dados/novo-bolsa-familia-disponibilizado-por-cpf-ou-nis": "Novo Bolsa Família: valores disponibilizados por CPF ou NIS",
    "/api-de-dados/novo-bolsa-familia-disponibilizado-beneficiario-por-municipio": "Novo Bolsa Família: beneficiários com valores disponibilizados por município",
    "/api-de-dados/orcamento-despesa": "Orçamento da despesa por ano, órgão, função, programa, ação e natureza",
    "/api-de-dados/orcamento-receita": "Orçamento da receita por ano, órgão e classificação da receita",
    "/api-de-dados/auxilio-brasil-disponibilizado-beneficiario-por-municipio": "Auxílio Brasil: beneficiários com valores disponibilizados por município",
    "/api-de-dados/auxilio-brasil-disponibilizado-por-cpf-ou-nis": "Auxílio Brasil: valores disponibilizados por CPF ou NIS",
    "/api-de-dados/auxilio-reconstrucao-por-municipio": "Auxílio Reconstrução: totais por município (mesAno AAAAMM, código IBGE)",
    "/api-de-dados/auxilio-reconstrucao-beneficiario-por-municipio": "Auxílio Reconstrução: beneficiários por município",
    "/api-de-dados/auxilio-reconstrucao-por-cpf-ou-nis": "Auxílio Reconstrução: parcelas por CPF ou NIS",
    "/api-de-dados/convenios/numero/emendas": "Emendas relacionadas a um convênio, pelo número do convênio",
    "/api-de-dados/emendas/apoios": "Apoios a emendas parlamentares, por emenda, apoiador ou empenho",
    "/api-de-dados/emendas/convenios": "Relação entre emendas parlamentares e convênios",
    "/api-de-dados/emendas/favorecido": "Emendas parlamentares recebidas por um favorecido (CPF/CNPJ) ou por código da emenda",
    "/api-de-dados/emendas/parcerias": "Parcerias de emendas parlamentares, por emenda ou parceria",
    "/api-de-dados/emendas/parcerias/plano-de-trabalho": "Plano de trabalho (metas, etapas e itens) das parcerias de emendas",
    "/api-de-dados/emendas/transferencias-especiais/plano-de-trabalho": "Plano de trabalho das emendas de transferências especiais",
    "/api-de-dados/auxilio-brasil-sacado-beneficiario-por-municipio": "Auxílio Brasil: beneficiários que sacaram, por município",
    "/api-de-dados/bolsa-familia-sacado-beneficiario-por-municipio": "Bolsa Família (antigo): beneficiários que sacaram, por município",
    "/api-de-dados/bolsa-familia-sacado-por-cpf-ou-nis": "Bolsa Família (antigo): parcelas sacadas por CPF ou NIS",
    "/api-de-dados/bolsa-familia-sacado-por-nis": "Bolsa Família (antigo): parcelas sacadas por NIS",
    "/api-de-dados/receitas": "Receitas públicas realizadas por período, órgão e classificação",
}
DEPRECATED = {"/api-de-dados/novo-bolsa-familia-sacado-por-nis", "/api-de-dados/novo-bolsa-familia-sacado-por-cpf-ou-nis",
              "/api-de-dados/novo-bolsa-familia-sacado-beneficiario-por-municipio"}
RESTRICTED = {"/api-de-dados/despesas/documentos-por-favorecido", "/api-de-dados/bolsa-familia-disponivel-por-cpf-ou-nis",
              "/api-de-dados/bolsa-familia-por-municipio", "/api-de-dados/bolsa-familia-sacado-por-nis",
              "/api-de-dados/auxilio-emergencial-beneficiario-por-municipio", "/api-de-dados/auxilio-emergencial-por-cpf-ou-nis",
              "/api-de-dados/auxilio-emergencial-por-municipio", "/api-de-dados/seguro-defeso-codigo"}

def tag_of(p):
    if p in copy["paths"]:
        return copy["paths"][p]["get"].get("tags", [""])[0]
    if "gas-do-povo" in p or "pe-de-meia" in p or "bolsa" in p or "auxilio" in p: return "Benefícios"
    if "/emendas" in p: return "Emendas parlamentares"
    if "/convenios" in p: return "Convênios do Poder Executivo Federal"
    if "orcamento" in p: return "Orçamento"
    if p.endswith("/receitas"): return "Receitas Públicas"
    return "Despesas Públicas"

def summary_of(p):
    if p in OWN_SUMMARY: return OWN_SUMMARY[p]
    return clean(copy["paths"][p]["get"].get("summary"))

def param(name, req, path):
    local = {}
    if path in copy["paths"]:
        local = {q["name"]: q for q in copy["paths"][path]["get"].get("parameters", [])}
    q = local.get(name)
    return {"name": name, "required": req, "in": "path" if "{" + name + "}" in path else "query",
            "type": INT.get(name) or (q.get("schema", {}).get("type") if q else None) or types.get(name, "string"),
            "description": (clean(q.get("description")) if q else "") or descs.get(name) or EXTRA_DESC.get(name, "")}

entries = {}
for l in official_lines:
    p, _, ps = l.partition("|")
    p = p.strip()
    names = [x.strip() for x in ps.split(",") if x.strip()]
    entries[p] = {"path": p, "tag": tag_of(p), "summary": summary_of(p),
                  "params": [param(n.rstrip("*"), n.endswith("*"), p) for n in names],
                  "source": "oficial-2026-12-21"}
for p, ops in copy["paths"].items():
    if p in entries: continue
    o = ops["get"]
    entries[p] = {"path": p, "tag": o.get("tags", [""])[0], "summary": OWN_SUMMARY.get(p) or clean(o.get("summary")),
                  "params": [param(q["name"], bool(q.get("required")), p) for q in o.get("parameters", [])],
                  "source": "copia-2026-11-24"}
for p, e in entries.items():
    e["deprecated"] = p in DEPRECATED
    e["restricted"] = p in RESTRICTED
    if p in copy["paths"]:
        e["description"] = clean(copy["paths"][p]["get"].get("description"))[:400]
    else:
        e["description"] = ""
res = sorted(entries.values(), key=lambda e: e["path"])
json.dump({"generated": "2026-12-21", "base_url": "https://api.portaldatransparencia.gov.br",
           "endpoints": res}, open(out, "w"), ensure_ascii=False, indent=1)
print(len(res), "endpoints", sum(e["restricted"] for e in res), "restritos")
missing = [e["path"] for e in res if not e["summary"]]
print("sem resumo:", missing)
