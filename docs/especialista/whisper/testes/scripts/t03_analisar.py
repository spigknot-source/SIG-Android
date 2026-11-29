#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T03 — ANÁLISE do oráculo de 6 fontes.

Lê `evidencias/T03/celulas/*/` (JSONs por passo + dumps uiautomator do host) e
gera `benchmarks/BENCH-WHISPER-T03-TEXTO.csv` + `.md`. TODA tabela do relatório
T03 sai daqui — nada é digitado à mão (regra 6 do prompt T03).

Vereditos por passo (prompt §B): OK, STALE, MISTURA, TRUNCADO, DUPLICADO,
VAZIO, RESUMO_ERRADO, ARQUIVO≠TELA, CLIPBOARD≠TELA, UI_DUMP≠VIEW,
COMMITTED_REESCRITO, SCROLL_PUXADO, SHARE≠TELA. Casos em que o instrumento não
alcança a fonte: UI_DUMP_AUSENTE / BLOQUEADO_ENV (documentados, não defeitos).

Uso: python scripts/t03_analisar.py
"""
import csv
import importlib.util
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import unescape

CAMPANHA = Path(__file__).resolve().parent.parent
EVID = CAMPANHA / "evidencias" / "T03"
CELULAS_DIR = EVID / "celulas"
BENCH_DIR = CAMPANHA / "benchmarks"
SCRIPTS = CAMPANHA / "scripts"


def _carregar_t01():
    spec = importlib.util.spec_from_file_location(
        "t01_harness", SCRIPTS / "t01_harness.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T01 = _carregar_t01()
normalizar = T01.normalizar
compacto = T01.compacto
referencia_de = T01.referencia_de
wer = T01.wer

MARCADORES = {
    "F-CURTO": "alfasete",
    "F-PAR-A": "bravotres",
    "F-PAR-B": "deltacinco",
    "F-SILENCIO": "",
}
MARCADOR_C1 = "colisaotras eira"  # F-LIVE-C1 normalizada+compacta
# Cenários/passos de rota VIVA (microfone vermelho ou branco via PCM
# injetado): sem `lastSession`/arquivo por desenho e sem marcador de fixture
# aplicável (o texto é fala contínua real). S09 "branco-fim" é rota ARQUIVO
# (grava e transcreve o WAV, com lastSession).
VIVA_CENARIOS = {"S06B", "S07A1", "S07A2", "S10", "S11"}
VIVA_PASSOS = {("S08", "vermelho-em-curso"), ("S08", "vermelho-fim"),
               ("S09", "vermelho-fim")}


def eh_viva(cenario, rotulo):
    return cenario in VIVA_CENARIOS or (cenario, rotulo) in VIVA_PASSOS


PRIORIDADE = ["STALE", "MISTURA", "EXPORT_STALE", "EXPORT≠TELA", "CLIPBOARD≠TELA", "VAZIO", "TRUNCADO", "DUPLICADO",
              "ARQUIVO≠TELA", "RESUMO_ERRADO",
              "UI_DUMP≠VIEW", "SHARE≠TELA", "COMMITTED_REESCRITO",
              "SCROLL_PUXADO"]


def texto_no_dump(xml: str, rid: str) -> str | None:
    """Texto do nó com resource-id `:id/<rid>`; None se dump ausente/ilegível."""
    if not xml or "<hierarchy" not in xml:
        return None
    # O `text=` vem ANTES do `resource-id=` no nó: casa o <node...> inteiro.
    m = re.search(r"<node\b[^>]*?resource-id=\"[^\"]*:id/" + re.escape(rid) +
                  r"\"[^>]*>", xml)
    if not m:
        return ""
    t = re.search(r'text="([^"]*)"', m.group(0))
    if not t:
        return ""
    s = t.group(1)
    s = s.replace("&#10;", "\n")
    return unescape(s, {"&quot;": '"', "&apos;": "'"})


# Flags benignas: qualidade do modelo / flutuação do instrumento — registradas,
# mas NÃO decidem veredito (mesma semântica da T02, que dava PASS com
# MARCADOR_AUSENTE). Defeito de integridade exige STALE/MISTURA/VAZIO/etc.
BENIGNO = {"MARCADOR_AUSENTE_NA_TELA", "A11Y≠VIEW", "A11Y_NAO_ACHOU"}


def julgar_passo(p: dict, a11y: dict, cenario: str) -> dict:
    """Aplica o oráculo de 6 fontes a UM passo. Devolve veredito + flags."""
    flags: list[str] = []
    rotulo = p.get("rotulo", "")
    fixture = (p.get("fixture") or "")
    bl = fixture[:-4] if fixture.lower().endswith((".wav", ".pcm")) else fixture
    viva = eh_viva(cenario, rotulo)
    # Só passo terminal de rota viva exige conteúdo/resumo (no meio do job a
    # tela ainda pode estar vazia e o cartão só sai no terminal).
    terminal = (rotulo == "pos-fim") or not viva
    modelo = (p.get("modelo") or "").strip()
    tela = p.get("src_tela") or ""
    arquivo = p.get("src_arquivo_txt") or ""
    resumo = p.get("src_resumo") or ""
    nt, na = normalizar(tela), normalizar(arquivo)
    ct = compacto(tela)

    esperado = "" if viva else MARCADORES.get(bl, "")

    # ---- 1. marcadores — SÓ rota arquivo (STALE/MISTURA/VAZIO/TRUNCADO/DUPLICADO)
    if not viva:
        if bl == "F-SILENCIO":
            if len(nt.split()) > 6:
                flags.append("ALUCINACAO({} palavras)".format(len(nt.split())))
        elif esperado:
            tem_esp = esperado in ct
            outros = {k: v for k, v in MARCADORES.items() if k != bl and v}
            estr = [k for k, v in outros.items() if v and v in ct]
            if not nt:
                flags.append("VAZIO")
            elif not tem_esp:
                flags.append("MARCADOR_AUSENTE_NA_TELA")
            if estr:
                flags.append(("STALE" if tem_esp else "MISTURA") +
                             "(tela:{})".format(",".join(estr)))
            if tem_esp:
                n_tela = ct.count(esperado)
                ref = referencia_de(bl) if bl in MARCADORES else ""
                n_ref = compacto(ref).count(esperado) if ref else 1
                if n_tela > max(n_ref, 1):
                    flags.append("DUPLICADO(marcador {}x)".format(n_tela))
        # TRUNCADO: tela é prefixo próprio do arquivo com diferença relevante.
        if nt and na and na.startswith(nt) and len(na) - len(nt) > 30:
            flags.append("TRUNCADO(faltam {}c)".format(len(na) - len(nt)))
    elif not nt and terminal:
        flags.append("VAZIO")

    # ---- 2. arquivo × tela (no viva, arquivo vazio é por desenho)
    if nt and na and nt != na:
        # arquivo do produto termina com \n + separador; tolera borda.
        if na.strip() != nt.strip() and not na.startswith(nt.strip()):
            flags.append("ARQUIVO≠TELA")
    elif nt and not na:
        if not viva:
            flags.append("ARQUIVO≠TELA")
    elif na and not nt:
        flags.append("TELA_VAZIA_ARQUIVO_CHEIO")

    # ---- 3/5. ações: Copiar / Compartilhar / Exportar
    a = p.get("acoes") or {}
    clip = a.get("copiar_clipboard", "")
    clip_antes = a.get("copiar_clipboard_antes", "")
    if "copiar_clipboard" in a:
        if clip and nt and normalizar(clip) != nt:
            flags.append("CLIPBOARD≠TELA")
        elif not clip and nt:
            flags.append("CLIPBOARD_VAZIO")
        # Retenção (T01-S5/S6): clipboard com texto de execução anterior
        # enquanto a tela está vazia (cancel/Limpar). A sentinela prova que o
        # clique atual não copiou nada novo.
        if not nt and clip_antes and normalizar(clip_antes) != nt:
            flags.append("CLIPBOARD≠TELA(retido={}c)".format(len(clip_antes)))
    sh = a.get("share") or {}
    if sh:
        env = (sh.get("texto_enviado") or "")
        if env != tela.strip():
            flags.append("SHARE≠TELA")
        if not sh.get("resolver_abriu"):
            flags.append("SHARE_SEM_HANDOFF")
    ex = a.get("exportar_envio") or {}
    if ex or a.get("exportar_ok"):
        if ex and not ex.get("resolver_abriu"):
            flags.append("EXPORT_SEM_HANDOFF")
        # Exportar com tela vazia entregando arquivo antigo = STALE de export.
        if not nt and (a.get("exportar_arquivo_chars") or 0) > 0:
            flags.append("EXPORT_STALE")
        # Exportar entregando arquivo DIFERENTE da tela (ex.: live mostra o
        # ao vivo mas o lastSession ainda é do job de arquivo anterior).
        elif nt and na and normalizar(na) != nt and (a.get("exportar_arquivo_chars") or 0) > 0:
            flags.append("EXPORT≠TELA")
    sv = a.get("salvar_pasta") or {}
    if sv and not sv.get("picker_abriu"):
        flags.append("SAVE_SEM_PICKER")

    # ---- 4. metadados: resumo
    rm = (p.get("resumo_modelo") or "").strip()
    if modelo and rm and normalizar(rm) != normalizar(modelo):
        flags.append("RESUMO_ERRADO(modelo={})".format(rm))
    # Resumo/status vazios só cobram em passo terminal (no meio do ao vivo o
    # cartão ainda não saiu; em rota arquivo todo passo é terminal).
    if terminal:
        if not resumo.strip():
            flags.append("RESUMO_VAZIO")
        if not (p.get("status") or "").strip():
            flags.append("STATUS_VAZIO")
    hw = (p.get("resumo_hardware") or "")
    be = p.get("backend_efetivo_label") or ""
    frag = {"CPU": "CPU", "GPU (Vulkan)": "Vulkan",
            "GPU (OpenCL)": "OpenCL"}.get(be, "")
    if frag and hw and frag.lower() not in hw.lower():
        flags.append("RESUMO_HW_ERRADO(hw={})".format(hw))

    # ---- 6. prova de tela fora do processo (árvore a11y serializada)
    arq_a11y = p.get("a11y_tree_arquivo") or ""
    xml = a11y.get(arq_a11y) if arq_a11y else None
    if arq_a11y:
        if xml is None:
            flags.append("A11Y_TREE_AUSENTE")
        else:
            dt = texto_no_dump(xml, "live_transcript_text")
            if dt is None:
                flags.append("A11Y_TREE_ILEGIVEL")
            elif dt != tela:
                flags.append("UI_DUMP≠VIEW")
    else:
        flags.append("UI_DUMP_NAO_PEDIDO")
    if "a11y_igual_view" in p and not p.get("a11y_igual_view"):
        if p.get("a11y_achou_tela"):
            flags.append("A11Y≠VIEW")

    # ---- S10/S11 (campos do run, não do passo)
    # (anexados pelo chamador via extra)

    veredito = "OK"
    graves = [f for f in flags if f not in BENIGNO]
    for v in PRIORIDADE:
        if any(f == v or f.startswith(v + "(") for f in graves):
            veredito = v
            break
    else:
        if graves:
            veredito = "DIVERGENTE"
    return {"veredito": veredito, "flags": flags}


def main() -> int:
    registros = []
    for d in sorted(CELULAS_DIR.iterdir()) if CELULAS_DIR.is_dir() else []:
        if not d.is_dir():
            continue
        a11y = {}
        for x in (d / "evid").glob("*.a11y.xml") if (d / "evid").is_dir() else []:
            a11y[x.name] = x.read_text(encoding="utf-8", errors="replace")
        cel = {}
        fc = d / "celula.json"
        if fc.is_file():
            try:
                cel = json.loads(fc.read_text(encoding="utf-8"))
            except Exception:
                pass
        for js in sorted(d.glob("*.json")):
            if js.name == "celula.json" or js.name.endswith("__parcial.json"):
                continue
            try:
                reg = json.loads(js.read_text(encoding="utf-8"))
            except Exception:
                continue
            if reg.get("schema") != "sig-whisper-t03-step/v1":
                continue
            if not isinstance(reg.get("passos"), list):
                continue
            for p in reg["passos"]:
                if not isinstance(p, dict) or "src_tela" not in p:
                    continue  # sub-registro de ações já julgado no passo pai
                # S10/S11: vereditos próprios do run anexados ao passo final.
                extra_flags = []
                if isinstance(reg.get("analise_committed"), dict):
                    r = reg["analise_committed"].get("reescritas_committed", 0)
                    if r and p.get("rotulo") == "pos-fim":
                        extra_flags.append("COMMITTED_REESCRITO({})".format(r))
                if reg.get("scroll_puxado") and p.get("rotulo") == "pos-fim":
                    extra_flags.append("SCROLL_PUXADO")
                j = julgar_passo(p, a11y, reg.get("cenario", ""))
                j["flags"] += extra_flags
                graves = [f for f in j["flags"] if f not in BENIGNO]
                for v in PRIORIDADE:
                    if any(f == v or f.startswith(v + "(") for f in graves):
                        j["veredito"] = v
                        break
                a = p.get("acoes") or {}
                registros.append({
                    "run_id": reg.get("run_id"),
                    "cenario": reg.get("cenario"),
                    "rep": reg.get("rep"),
                    "passo": p.get("rotulo"),
                    "fixture": p.get("fixture"),
                    "modelo": p.get("modelo"),
                    "backend_efetivo": p.get("backend_efetivo_label"),
                    "tela_chars": p.get("tela_chars"),
                    "arquivo_chars": p.get("arquivo_chars"),
                    "veredito": j["veredito"],
                    "flags": "; ".join(j["flags"]),
                    "resumo_modelo": p.get("resumo_modelo"),
                    "clip_chars": a.get("copiar_chars"),
                    "clip_ok": (("copiar_clipboard" not in a) or
                                (normalizar(a.get("copiar_clipboard") or "") ==
                                 normalizar(p.get("src_tela") or ""))),
                    "dump_ok": not any(f.startswith("UI_DUMP") or f.startswith("A11Y_TREE")
                                       for f in j["flags"]),
                    "dump_arquivo": p.get("a11y_tree_arquivo"),
                    "dump_ack": p.get("a11y_tree_ok"),
                    "share_ok": (("share" not in a) or
                                 (a.get("share") or {}).get("resolver_abriu", False)),
                    "export_ok": (("exportar_envio" not in a) or
                                  (a.get("exportar_envio") or {}).get("resolver_abriu", False)),
                    "save_picker": ((a.get("salvar_pasta") or {}).get("picker_abriu")
                                    if "salvar_pasta" in a else None),
                    "temp_c": p.get("temp_c"),
                    "temp_pos_host_c": cel.get("temp_pos_c"),
                    "so_sha16": (reg.get("so_lab_sha256") or "")[:16],
                })

    if not registros:
        print("nenhum passo T03 em {}".format(CELULAS_DIR))
        return 1

    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    cols = ["run_id", "cenario", "rep", "passo", "fixture", "modelo",
            "backend_efetivo", "tela_chars", "arquivo_chars", "veredito",
            "flags", "resumo_modelo", "clip_chars", "clip_ok", "dump_arquivo",
            "dump_ack", "dump_ok", "share_ok", "export_ok", "save_picker", "temp_c",
            "temp_pos_host_c", "so_sha16"]
    csv_path = BENCH_DIR / "BENCH-WHISPER-T03-TEXTO.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(registros, key=lambda x: (x["run_id"] or "", x["rep"] or 0,
                                                  x["passo"] or "")):
            w.writerow(r)
    print("CSV: {} ({} passos)".format(csv_path, len(registros)))

    md_path = escrever_bench_md(registros)
    print("MD:  {}".format(md_path))
    return 0


def _conta(registros, chave):
    tot = {}
    for r in registros:
        tot[r[chave]] = tot.get(r[chave], 0) + 1
    return tot


def escrever_bench_md(registros) -> Path:
    L = []
    A = L.append
    A("# BENCH WHISPER T03 — texto (Whisper.cpp, oráculo de 6 fontes)")
    A("")
    A("> Gerado por `scripts/t03_analisar.py` a partir dos JSONs de passo + "
      "árvores de acessibilidade serializadas fora do processo (`*.a11y.xml`; "
      "o `uiautomator dump` do host só vale onde não há instrumentação — P03). "
      "Fixtures de arquivo com marcador único; passos de rota viva não usam "
      "marcador (texto de fala contínua real).")
    A("")
    A("Fontes por passo: (1) tela em processo + spans, (2) árvore de "
      "acessibilidade serializada fora do processo + screenshot + confronto "
      "view×a11y em processo, (3) `lastSession.txtFile`, (4) `terminal_text` "
      "+ JSONL do lab, (5) Copiar/Compartilhar/Exportar/Salvar reais, "
      "(6) `resumo_text` + `status` + `output_file_name` (+ visibilidade).")
    A("")
    A("## 1. Cenários — resumo por cenário")
    A("")
    A("| cenário | reps | passos | OK | vereditos não-OK |")
    A("|---|---|---:|---:|---|")
    cen = {}
    for r in registros:
        cen.setdefault(r["cenario"], []).append(r)
    for c in sorted(cen):
        rs = cen[c]
        reps = sorted({x["rep"] for x in rs})
        oks = sum(1 for x in rs if x["veredito"] == "OK")
        outros = _conta([x for x in rs if x["veredito"] != "OK"], "veredito")
        A("| `{}` | {} | {} | {} | {} |".format(
            c, len(reps), len(rs), oks,
            ", ".join("{}={}".format(k, v) for k, v in sorted(outros.items())) or "—"))
    A("")
    A("## 2. Todos os passos (amostras, não só agregados)")
    A("")
    A("| cenário | rep | passo | fixture | modelo | backend | tela | arq | veredito | flags |")
    A("|---|---|---|---|---|---|---:|---:|---|---|")
    for r in sorted(registros, key=lambda x: (x["cenario"] or "", x["rep"] or 0,
                                              x["passo"] or "")):
        A("| `{}` | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r["cenario"], r["rep"], r["passo"], r["fixture"] or "—",
            r["modelo"] or "—", r["backend_efetivo"] or "—",
            r["tela_chars"], r["arquivo_chars"], r["veredito"],
            (r["flags"] or "")[:160]))
    A("")
    A("## 3. Ações de saída por passo com ações")
    A("")
    A("| cenário | rep | passo-pai | clip==tela | share handoff | export handoff | save picker |")
    A("|---|---|---|---|---|---|---|")
    for r in sorted(registros, key=lambda x: (x["cenario"] or "", x["rep"] or 0,
                                              x["passo"] or "")):
        if r["clip_chars"] is None and r["share_ok"] is None and r["save_picker"] is None:
            continue
        A("| `{}` | {} | {} | {} | {} | {} | {} |".format(
            r["cenario"], r["rep"], r["passo"], r["clip_ok"], r["share_ok"],
            r["export_ok"], r["save_picker"]))
    A("")
    p = BENCH_DIR / "BENCH-WHISPER-T03-TEXTO.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return p


if __name__ == "__main__":
    sys.exit(main())
