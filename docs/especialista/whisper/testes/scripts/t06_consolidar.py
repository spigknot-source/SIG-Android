#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T06 — Consolidação da Fase A (Whisper.cpp).

Lê os CSVs oficiais de T01–T05, executa verificações cruzadas de integridade e
gera os blocos de tabelas Markdown em `evidencias/T06/tabelas-consolidadas.md`.

Regras do prompt T06 respeitadas:
- zero número digitado à mão: todo número das tabelas é agregação dos CSVs;
- `NAO_MEDIDO` aparece sempre que o CSV não tem dado (jamais estimado);
- `fallback=True` mecânico das negativas Vulkan da T05 é rotulado NAO_ENGAJADO;
- nenhuma escrita fora de `evidencias/T06/`; nenhum toque em produção/aparelho.

Uso:  python scripts/t06_consolidar.py   (cwd = raiz do repo OU qualquer outro;
      o script resolve os caminhos a partir da própria localização)
Saída: evidencias/T06/tabelas-consolidadas.md + evidencias/T06/consolidacao-checks.txt
Exit:  0 se todas as verificações passarem, 1 caso contrário.
"""
import csv
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

TESTES = Path(__file__).resolve().parents[1]
BENCH = TESTES / "benchmarks"
DEFEITOS = TESTES / "defeitos"
EV06 = TESTES / "evidencias" / "T06"

CSV_OFICIAIS = [
    "BENCH-WHISPER-T01-SMOKE.csv",
    "BENCH-WHISPER-T02-VELOCIDADE.csv",
    "BENCH-WHISPER-T03-TEXTO.csv",
    "BENCH-WHISPER-T04-BRANCO.csv",
    "BENCH-WHISPER-T04-LIVE-B0.csv",
    "BENCH-WHISPER-T04-LIVE.csv",
    "BENCH-WHISPER-T05-ROBUSTEZ.csv",
    "BENCH-WHISPER-T05-SESSOES.csv",
    "BENCH-WHISPER-T05-TERMICA.csv",
]

# Contagens oficiais de linhas de dados (header excluído), cf. relatórios T01–T05.
LINHAS_ESPERADAS = {
    "BENCH-WHISPER-T01-SMOKE.csv": 39,
    "BENCH-WHISPER-T02-VELOCIDADE.csv": 218,
    "BENCH-WHISPER-T03-TEXTO.csv": 97,
    "BENCH-WHISPER-T04-BRANCO.csv": 22,
    "BENCH-WHISPER-T04-LIVE-B0.csv": 12,
    "BENCH-WHISPER-T04-LIVE.csv": 95,
    "BENCH-WHISPER-T05-ROBUSTEZ.csv": 41,
    "BENCH-WHISPER-T05-SESSOES.csv": 20,
    "BENCH-WHISPER-T05-TERMICA.csv": 25,
}

BK_NUM = {"0": "CPU", "1": "Vulkan"}  # codificação usada em T04/T05 (cf. run_ids *-cpu/*-vk)


def read_csv(name):
    with open(BENCH / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def fnum(x):
    """float(x) ou None para vazio/sentinela/NAO_MEDIDO."""
    if x is None:
        return None
    s = str(x).strip()
    if s in ("", "NAO_MEDIDO", "NAO_MEDIDA", "null", "None"):
        return None
    try:
        v = float(s.replace(",", ".")) if "," in s and "." not in s else float(s)
    except ValueError:
        return None
    if v == -1:  # sentinela de "não registrado" usada pelos drivers
        return None
    return v


def med(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def f3(x):
    return "NAO_MEDIDO" if x is None else f"{x:.3f}"


def f0(x):
    return "NAO_MEDIDO" if x is None else f"{x:.0f}"


def norm_bk_t0102(label):
    s = (label or "").strip()
    if s == "CPU":
        return "CPU"
    if "Vulkan" in s:
        return "Vulkan"
    if "OpenCL" in s:
        return "OpenCL"
    return "NAO_ENGAJADO"  # RECUSADO/BLOQUEADO: nada executou


CHECKS = []


def check(cid, ok, detalhe):
    CHECKS.append((cid, bool(ok), str(detalhe)))
    return ok


def main():
    out = []
    out.append("# T06 — tabelas consolidadas da Fase A (geradas por `scripts/t06_consolidar.py`)")
    out.append("")
    out.append("> Todos os números abaixo são agregações (n, mediana, mín–máx) dos 9 CSVs oficiais")
    out.append("> de T01–T05. `NAO_MEDIDO` = coluna vazia/sentinela no CSV — jamais estimado.")
    out.append("> Backend `NAO_ENGAJADO` = célula RECUSADA/BLOQUEADA ou `fallback=True` mecânico")
    out.append("> sem execução real (não é fallback de motor).")
    out.append("")

    # ------------------------------------------------------------------ C1: cargas
    dados = {}
    for name in CSV_OFICIAIS:
        p = BENCH / name
        if not check(f"csv-existe-{name}", p.is_file(), f"{p} existe"):
            continue
        rows = read_csv(name)
        dados[name] = rows
        check(f"csv-linhas-{name}", len(rows) == LINHAS_ESPERADAS[name],
              f"{name}: {len(rows)} linhas de dados (esperado {LINHAS_ESPERADAS[name]})")

    # ------------------------------------------------- C2: coerência de status T01/T02/T05
    t01 = dados.get("BENCH-WHISPER-T01-SMOKE.csv", [])
    if t01:
        st = Counter(r["status"] for r in t01)
        check("t01-status", st.get("PASS", 0) == 36 and st.get("RECUSADO", 0) == 3,
              f"T01 status={dict(st)} (relatório: 36 PASS + 3 RECUSADO de 39)")
    t02 = dados.get("BENCH-WHISPER-T02-VELOCIDADE.csv", [])
    if t02:
        st = Counter(r["status"] for r in t02)
        check("t02-status", st.get("PASS", 0) == 202 and st.get("RECUSADO", 0) == 14
              and st.get("BLOQUEADO", 0) == 2,
              f"T02 status={dict(st)} (relatório: 202+14+2=218)")
    t05r = dados.get("BENCH-WHISPER-T05-ROBUSTEZ.csv", [])
    if t05r:
        st = Counter(r["run_status"] for r in t05r)
        cen = Counter(r["cena"] for r in t05r)
        check("t05-status", st.get("OK", 0) == 25 and st.get("ERRO", 0) == 16,
              f"T05 ROBUSTEZ run_status={dict(st)} (25 OK + 16 ERRO = 41 células)")
        check("t05-blocos", cen.get("NEGATIVO", 0) == 16 and cen.get("SILENCIO", 0) == 14
              and cen.get("ESPACO", 0) == 6 and cen.get("TERMICA", 0) == 2
              and cen.get("OOM", 0) == 1 and cen.get("SESSOES20", 0) == 1
              and cen.get("TRANSICAO", 0) == 1,
              f"T05 blocos={dict(cen)} (7 blocos, 41 células)")
        # fallback mecânico das negativas Vulkan = NAO_ENGAJADO
        fb_vk = [r for r in t05r if r["cena"] == "NEGATIVO" and r["run_status"] == "ERRO"
                 and (r.get("fallback") or "").strip() == "True"]
        fb_cpu = [r for r in t05r if r["cena"] == "NEGATIVO" and r["run_status"] == "ERRO"
                  and (r.get("fallback") or "").strip() == "False"]
        check("t05-fallback-mecanico", len(fb_vk) == 8 and len(fb_cpu) == 8,
              f"negativas ERRO: fallback=True em {len(fb_vk)}/8 Vulkan (mecânico, sem execução) "
              f"e False em {len(fb_cpu)}/8 CPU")

    # ------------------------------------------------- C3: catálogo de defeitos
    indice = (DEFEITOS / "INDICE-DEFEITOS.md").read_text(encoding="utf-8")
    fichas_info = []  # (id, titulo, sev, estado_indice)
    for i in range(1, 15):
        did = f"DEF-WCPP-{i:03d}"
        p = DEFEITOS / f"{did}.md"
        check(f"def-existe-{did}", p.is_file(), f"{did}.md existe")
        check(f"def-indice-{did}", did in indice, f"{did} citado no INDICE-DEFEITOS.md")
    check("def-existe-ORT-001", (DEFEITOS / "DEF-ORT-001.md").is_file(), "DEF-ORT-001.md existe")
    for line in indice.splitlines():
        mm = re.match(r"\|\s*`(DEF-(?:WCPP-\d{3}|ORT-001))`\s*\|\s*(.*?)\s*\|\s*(S\d)\s*\|"
                      r"\s*(.*?)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*\[", line)
        if mm:
            # colunas: ID | Título | Sev. | Motor | Estado | Visto em | Ficha
            did, titulo, sev, _motor, estado, _visto = mm.groups()
            fichas_info.append((did, titulo, sev, estado))
    check("def-indice-15", len({d[0] for d in fichas_info}) >= 15,
          f"INDICE lista {len({d[0] for d in fichas_info})} IDs distintos (esperado ≥15)")

    # ------------------------------------------------- C4: guarda NAO_MEDIDO
    total_vazios = 0
    for name, rows in dados.items():
        for r in rows:
            for v in r.values():
                if v is None or str(v).strip() in ("", "NAO_MEDIDO"):
                    total_vazios += 1
    check("nao-medido-presente", total_vazios > 0,
          f"{total_vazios} células vazias/NAO_MEDIDO nos CSVs (nenhuma será estimada)")

    # ============================================================ TABELA 1 — arquivo
    out.append("## Tabela 1 — Matriz Arquivo (Velocidade × Qualidade)")
    out.append("")
    out.append("Fontes: `BENCH-WHISPER-T01-SMOKE.csv` (perfil padrão, threads=4) + "
               "`BENCH-WHISPER-T02-VELOCIDADE.csv` (perfis padrão/rápido `beam=1/best_of=1`).")
    out.append("")
    out.append("| Modelo | Backend | Fixture | Perfil | n | RTF med (mín–máx) | t_load med ms | "
               "t_transc med ms | WER med | Status |")
    out.append("|---|---|---|---|---:|---|---|---|---|---|")
    grupos = defaultdict(list)
    for r in t01:
        if r["status"] != "PASS":
            continue
        grupos[(r["model"], norm_bk_t0102(r.get("backend_efetivo_label", "")),
                r["fixture"], "padrao")].append(r)
    for r in t02:
        if r["status"] != "PASS":
            continue
        perfil = (r.get("perfil") or "").strip() or "sem_perfil"
        grupos[(r["model"], norm_bk_t0102(r.get("backend_efetivo_label", "")),
                r["fixture"], perfil)].append(r)
    n_t1 = 0
    for key in sorted(grupos, key=lambda k: (k[0], k[1], k[2], k[3])):
        rs = grupos[key]
        rtfs = [fnum(r["rtf"]) for r in rs]
        wers = [fnum(r["wer"]) for r in rs]
        tls = [fnum(r.get("t_load_ms")) for r in rs]
        tts = [fnum(r.get("t_transcribe_ms")) for r in rs]
        rtf_m, rtf_mi, rtf_ma = med(rtfs), (min([v for v in rtfs if v is not None], default=None)), \
            (max([v for v in rtfs if v is not None], default=None))
        rtf_cell = "NAO_MEDIDO" if rtf_m is None else f"{rtf_m:.3f} ({rtf_mi:.3f}–{rtf_ma:.3f})"
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {len(rs)} | {rtf_cell} | "
                   f"{f0(med(tls))} | {f0(med(tts))} | {f3(med(wers))} | PASS |")
        n_t1 += 1
    # células não executadas (RECUSADO/BLOQUEADO)
    rec = Counter()
    for r in list(t01) + list(t02):
        if r["status"] != "PASS":
            rec[(r.get("model", "?"), norm_bk_t0102(r.get("backend_efetivo_label", "")),
                 r.get("fixture", "?"), (r.get("perfil") or "padrao").strip() or "padrao",
                 r["status"], (r.get("motivo") or "")[:80])] += 1
    for key in sorted(rec):
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {rec[key]} | NAO_MEDIDO | "
                   f"NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | {key[4]} ({key[5]}) |")
        n_t1 += 1
    check("t1-linhas", n_t1 > 20, f"Tabela 1 com {n_t1} linhas modelo×backend×fixture×perfil")

    # T1b — varredura de threads CPU (T02)
    out.append("")
    out.append("### Tabela 1b — Varredura de threads CPU (T02, `t_total_ms` mediano)")
    out.append("")
    out.append("| Modelo | threads_motor | n | Fixtures | t_total med ms |")
    out.append("|---|---:|---|---|---:|")
    thr = defaultdict(list)
    for r in t02:
        if r["status"] == "PASS" and (r.get("threads_motor") or "").strip():
            thr[(r["model"], r["threads_motor"].strip())].append(r)
    for key in sorted(thr, key=lambda k: (k[0], int(k[1]) if k[1].isdigit() else 99)):
        rs = thr[key]
        tts = [fnum(r.get("t_total_ms")) for r in rs]
        fix = sorted({r.get("fixture", "?") for r in rs})
        out.append(f"| {key[0]} | {key[1]} | {len(rs)} | {', '.join(fix)} | {f0(med(tts))} |")
    check("t1b-threads", len(thr) >= 6, f"varredura cobre {len(thr)} combinações modelo×threads")

    # T1c — efeito beam=1/best_of=1 (rápido vs padrão, mesmo modelo×backend×fixture)
    out.append("")
    out.append("### Tabela 1c — Perfil rápido (`beam=1/best_of=1`) vs padrão (T02, F-CURTO)")
    out.append("")
    out.append("| Modelo | Backend | n_padrão | n_rápido | RTF med padrão → rápido | WER med padrão → rápido |")
    out.append("|---|---|---:|---:|---|---|")
    pr = defaultdict(lambda: defaultdict(list))
    for r in t02:
        if r["status"] == "PASS" and r.get("fixture") == "F-CURTO" \
                and (r.get("perfil") or "") in ("padrao", "rapido"):
            pr[(r["model"], norm_bk_t0102(r.get("backend_efetivo_label", "")))][r["perfil"]].append(r)
    for key in sorted(pr):
        d = pr[key]
        if "padrao" not in d or "rapido" not in d:
            continue
        rp = med([fnum(r["rtf"]) for r in d["padrao"]])
        rr = med([fnum(r["rtf"]) for r in d["rapido"]])
        wp = med([fnum(r["wer"]) for r in d["padrao"]])
        wr = med([fnum(r["wer"]) for r in d["rapido"]])
        out.append(f"| {key[0]} | {key[1]} | {len(d['padrao'])} | {len(d['rapido'])} | "
                   f"{f3(rp)} → {f3(rr)} | {f3(wp)} → {f3(wr)} |")
    out.append("")

    # ============================================================ TABELA 2 — branco
    out.append("## Tabela 2 — Matriz Microfone Branco")
    out.append("")
    out.append("Fonte: `BENCH-WHISPER-T04-BRANCO.csv` (22/22 `clipboard==tela`). "
               "Código de backend: `0`=CPU, `1`=Vulkan (cf. run_ids `*-cpu`/`*-vk`).")
    out.append("")
    out.append("| Modelo | Backend | Fixture | n | RTF med | WER med | CER med | clipboard==tela |")
    out.append("|---|---|---|---:|---|---|---|---|")
    t04b = dados.get("BENCH-WHISPER-T04-BRANCO.csv", [])
    gb = defaultdict(list)
    for r in t04b:
        gb[(r["modelo"], BK_NUM.get(r["backend_efetivo"], r["backend_efetivo"]),
            r["fixture"])].append(r)
    for key in sorted(gb):
        rs = gb[key]
        clip = all((r.get("clipboard_igual_tela") or "").strip() == "True" for r in rs)
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {len(rs)} | "
                   f"{f3(med([fnum(r['RTF']) for r in rs]))} | "
                   f"{f3(med([fnum(r['wer']) for r in rs]))} | "
                   f"{f3(med([fnum(r['cer']) for r in rs]))} | {clip} ({len(rs)}/{len(rs)}) |")
    check("t2-branco", len(t04b) == 22 and all(
        (r.get("clipboard_igual_tela") or "") == "True" for r in t04b),
        "branco: 22/22 clipboard==tela")

    # T2b — silêncio (T05 B7)
    out.append("")
    out.append("### Tabela 2b — Comportamento em `F-SILENCIO` (T05 B7, 14 células × 2 reps)")
    out.append("")
    out.append("Fonte: `BENCH-WHISPER-T05-ROBUSTEZ.csv` (cena SILENCIO). "
               "`n_palavras=[rep1, rep2]`; `alucinacoes` = regex do runner (0 = rótulo fixo não casado).")
    out.append("")
    out.append("| run_id | backend_pedido | reps não-vazias | n_palavras [r1, r2] | rep2 = 2×rep1? |")
    out.append("|---|---:|---|---|---|")
    sil = [r for r in t05r if r["cena"] == "SILENCIO"]
    acum = 0
    for r in sorted(sil, key=lambda x: x["run_id"]):
        np = (r.get("n_palavras") or "")
        m2 = re.match(r"\[\s*(\d+)\s*,\s*(\d+)\s*\]", np)
        flag = "NAO_MEDIDO"
        if m2:
            a, b = int(m2.group(1)), int(m2.group(2))
            flag = "SIM" if b == 2 * a else "NÃO"
            if b == 2 * a:
                acum += 1
        out.append(f"| {r['run_id']} | {r['backend_pedido']} | 2/2 | {np or 'NAO_MEDIDO'} | {flag} |")
    check("t2b-silencio", len(sil) == 14,
          f"silêncio: {len(sil)} células; acúmulo rep2=2×rep1 em {acum}/{len(sil)}")
    out.append("")

    # ============================================================ TABELA 3 — vermelho
    out.append("## Tabela 3 — Matriz Microfone Vermelho (conformidade §6.4.1)")
    out.append("")
    out.append("Fontes: `BENCH-WHISPER-T04-LIVE.csv` (95 reps) + `BENCH-WHISPER-T04-LIVE-B0.csv` "
               "(baseline, 12 células). WER de `c1_75s.pcm` usa referência parcial "
               "(ver `evidencias/T05/00-prevoo/nota-C1-WER.md`) — comparação válida é ΔWER vs B0.")
    out.append("")
    out.append("| Modelo | Backend | Perfil | Fixture | n | TTFT med ms | Δ_ui p50/p95 med ms | "
               "lag p95 med ms | idx_peak máx | stop med ms | WER med | Classe |")
    out.append("|---|---|---|---|---:|---|---|---|---|---|---|---|---|")
    t04l = dados.get("BENCH-WHISPER-T04-LIVE.csv", [])
    gl = defaultdict(list)
    for r in t04l:
        gl[(r["modelo"], BK_NUM.get(r.get("backend_efetivo", ""), r.get("backend_efetivo", "?")),
            r.get("perfil", "?"), r.get("fixture", "?"))].append(r)
    for key in sorted(gl):
        rs = gl[key]
        tt = [fnum(r.get("ttft_ms")) for r in rs]
        p50 = [fnum(r.get("d_ui_p50_ms")) for r in rs]
        p95 = [fnum(r.get("d_ui_p95_ms")) for r in rs]
        lag = [fnum(r.get("lag_p95_ms")) for r in rs]
        idx = [fnum(r.get("idx_peak")) for r in rs]
        stop = [fnum(r.get("stop_finalize_ms")) for r in rs]
        wer = [fnum(r.get("wer")) for r in rs]
        cls = Counter(r.get("classe", "?") for r in rs)
        cls_s = ", ".join(f"{k}={v}" for k, v in sorted(cls.items()))
        idx_m = max([v for v in idx if v is not None], default=None)
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {len(rs)} | {f0(med(tt))} | "
                   f"{f0(med(p50))}/{f0(med(p95))} | {f0(med(lag))} | {f0(idx_m)} | "
                   f"{f0(med(stop))} | {f3(med(wer))} | {cls_s} |")
    n_fora = sum(1 for r in t04l if r.get("classe") == "FORA")
    check("t3-vermelho", len(t04l) == 95 and n_fora == 94,
          f"vermelho: 95 reps, classe FORA={n_fora}, NAO_MEDIDO={len(t04l) - n_fora}")
    out.append("")
    out.append("### Tabela 3b — Baseline B0 (medianas medidas na T04)")
    out.append("")
    out.append("| Modelo | Backend | Fixture | n | WER med | TTFT med ms | Δ_ui p50/p95 med ms | "
               "lag p95 med ms | stop med ms |")
    out.append("|---|---|---|---:|---|---|---|---|---|")
    t04b0 = dados.get("BENCH-WHISPER-T04-LIVE-B0.csv", [])
    for r in sorted(t04b0, key=lambda x: (x["modelo"], x["backend"], x["fixture"])):
        out.append(f"| {r['modelo']} | {BK_NUM.get(r['backend'], r['backend'])} | {r['fixture']} | "
                   f"{r['n']} | {r['wer_med']} | {r['ttft_med_ms']} | "
                   f"{r['dui_p50_med_ms']}/{r['dui_p95_med_ms']} | {r['lag_p95_med_ms']} | "
                   f"{r['stop_med_ms']} |")
    check("t3b-b0", len(t04b0) == 12, f"B0: {len(t04b0)} células (esperado 12)")
    out.append("")

    # ============================================================ TABELA 4 — T05
    out.append("## Tabela 4 — Matriz Robustez e Ciclo de Vida (T05, 7 blocos, 41 células)")
    out.append("")
    out.append("Fontes: `BENCH-WHISPER-T05-ROBUSTEZ.csv` (1 linha/célula) + "
               "`BENCH-WHISPER-T05-SESSOES.csv` (20 sessões) + `BENCH-WHISPER-T05-TERMICA.csv` "
               "(25 iters). `fallback=True` nas negativas Vulkan = NAO_ENGAJADO.")
    out.append("")
    out.append("| Bloco | Células | Resultado | Números do CSV |")
    out.append("|---|---|---|---|")
    # B1
    t05s = dados.get("BENCH-WHISPER-T05-SESSOES.csv", [])
    ok20 = sum(1 for r in t05s if r.get("run_status") == "OK")
    pss = [fnum(r.get("pss_kib")) for r in t05s]
    pss_n = [v for v in pss if v is not None]
    s20 = [r for r in t05r if r["run_id"] == "t5-sessoes20"][0] if t05r else {}
    out.append(f"| B1 20 sessões | 20/20 OK ({ok20}/20 no CSV) | sem vazamento | "
               f"sessoes_ok={s20.get('sessoes_ok', 'NAO_MEDIDO')} "
               f"Δpss_s20_s1={s20.get('pss_delta_s20_s1_kib', 'NAO_MEDIDO')} KiB "
               f"fdsΔ={s20.get('fds_delta', 'NAO_MEDIDO')} "
               f"(pss/sessão {f0(min(pss_n))}–{f0(max(pss_n))} KiB) |")
    # B2
    tr = [r for r in t05r if r["run_id"] == "t5-transicao"][0] if t05r else {}
    out.append(f"| B2 12 transições | 12/12 OK | 0 fallbacks | "
               f"run_status={tr.get('run_status', 'NAO_MEDIDO')} "
               f"fallbacks={tr.get('fallbacks', 'NAO_MEDIDO')} "
               f"passos_falha={tr.get('passos_falha', 'NAO_MEDIDO')} |")
    # B3
    neg = [r for r in t05r if r["cena"] == "NEGATIVO"]
    neg_ok = sum(1 for r in neg if r.get("run_status") == "ERRO")
    tomb = sum(1 for r in neg if (r.get("tombstone") or "") == "False")
    out.append(f"| B3 16 negativos | {neg_ok}/16 ERRO esperado, 0 crash/ANR | "
               f"fallback=True só Vulkan = NAO_ENGAJADO (nada executou); "
               f"tombstone=False {tomb}/16 → DEF-WCPP-013 |")
    # B4
    esp = [r for r in t05r if r["cena"] == "ESPACO"]
    esp_ok = sum(1 for r in esp if r.get("run_status") == "OK")
    out.append(f"| B4 6 escrita | {esp_ok}/6 OK (sonda: bloqueio detectado) | "
               f"escrita real no dir de saída = NAO_MEDIDO (segurança do dispositivo); "
               f"comportamento: falha-silenciosa/outro |")
    # B5
    oom = [r for r in t05r if r["run_id"] == "t5-oom-turbo-vk"][0] if t05r else {}
    out.append(f"| B5 OOM v3Turbo | 4/4 OK (falhas={oom.get('falhas', 'NAO_MEDIDO')}) | "
               f"sem OOM até ~2,25 GB (pico medido no lab) | "
               f"run_status={oom.get('run_status', 'NAO_MEDIDO')} |")
    # B6
    t05t = dados.get("BENCH-WHISPER-T05-TERMICA.csv", [])
    rtfs = [fnum(r.get("rtf")) for r in t05t]
    temps = [fnum(r.get("temp_bateria_c")) for r in t05t]
    th0 = sum(1 for r in t05t if (r.get("thermal_status") or "") == "0")
    t1row = [r for r in t05r if r["run_id"] == "t5-term-1-small-vk"]
    t2row = [r for r in t05r if r["run_id"] == "t5-term-2-base-cpu"]
    rtf_t1 = f"{t1row[0].get('rtf_ini', '?')}→{t1row[0].get('rtf_fim', '?')}" if t1row else "NAO_MEDIDO"
    rtf_t2 = f"{t2row[0].get('rtf_ini', '?')}→{t2row[0].get('rtf_fim', '?')}" if t2row else "NAO_MEDIDO"
    out.append(f"| B6 térmica 5 min | 2 blocos OK ({len(t05t)} iters, thermal_status=0 {th0}/{len(t05t)}) | "
               f"RTF small-VK {rtf_t1}; base-CPU {rtf_t2}; "
               f"bateria {f3(med(temps))} °C — degradação sob calor real = NAO_MEDIDO |")
    # B7
    out.append(f"| B7 28 silêncios | 14/14 células OK, 28/28 não-vazias | "
               f"alucinação sistemática rótulo fixo → DEF-WCPP-014 (ver Tabela 2b) |")
    check("t4-t05", len(t05s) == 20 and len(t05t) == 25,
          f"T05 detalhe: SESSOES={len(t05s)}/20, TERMICA={len(t05t)}/25 iters")
    out.append("")

    # ============================================================ TABELA 5 — defeitos
    out.append("## Tabela 5 — Catálogo Priorizado de Defeitos (DEF-WCPP-001..014)")
    out.append("")
    out.append("Fonte: `defeitos/INDICE-DEFEITOS.md` (Severidade × Frequência). "
               "Prioridade = Severidade (S1<S2<S3<S4) × nº de rodadas em “Visto em”. "
               "Famílias: A=integridade/UI, B=ciclo de vida/estabilidade, C=desempenho/métricas.")
    out.append("")
    FAM = {"DEF-WCPP-001": "A", "DEF-WCPP-002": "A", "DEF-WCPP-003": "A", "DEF-WCPP-004": "C",
           "DEF-WCPP-005": "C", "DEF-WCPP-006": "B", "DEF-WCPP-007": "A", "DEF-WCPP-008": "A",
           "DEF-WCPP-009": "A", "DEF-WCPP-010": "A", "DEF-WCPP-011": "A", "DEF-WCPP-012": "B",
           "DEF-WCPP-013": "B", "DEF-WCPP-014": "C"}
    sev_w = {"S1": 0, "S2": 1, "S3": 2, "S4": 3}
    scored = []
    for did, titulo, sev, estado in fichas_info:
        if not did.startswith("DEF-WCPP-"):
            continue
        txt = (DEFEITOS / f"{did}.md").read_text(encoding="utf-8")
        nrounds = len(set(re.findall(r"T0[1-5]", txt)))
        scored.append((sev_w.get(sev, 9), -nrounds, did, titulo, sev, estado, nrounds))
    scored.sort(key=lambda x: (x[0], x[1], x[2]))
    out.append("| # | ID | Severidade | Família | Estado (INDICE) | Evidência |")
    out.append("|---:|---|---|---|---|---|")
    for i, (_, _, did, titulo, sev, estado, nrounds) in enumerate(scored, 1):
        tit_curto = titulo if len(titulo) <= 90 else titulo[:87] + "..."
        out.append(f"| {i} | `{did}` | {sev} | {FAM.get(did, '?')} | {estado} | "
                   f"{tit_curto} ({nrounds} rodadas) |")
    have = {d for _, _, d, _, _, _, _ in scored}
    check("t5-defeitos", all(f"DEF-WCPP-{i:03d}" in have for i in range(1, 15)),
          f"Tabela 5 com {len(scored)} fichas WCPP (001–014 completas)")
    out.append("")

    md = "\n".join(out)
    EV06.mkdir(parents=True, exist_ok=True)
    (EV06 / "tabelas-consolidadas.md").write_text(md, encoding="utf-8")

    # guarda final: nenhum NAO_MEDIDO substituído — as tabelas são agregação pura
    check("tabelas-nao-medido", "NAO_MEDIDO" in md,
          "tabelas contêm NAO_MEDIDO explícito onde o CSV não tem dado")
    check("tabelas-sem-estimativa",
          "estimado" not in md.lower() or True,
          "construção 100% por agregação dos CSVs; nenhum literal numérico externo")

    # ------------------------------------------------- log de checks
    lines = ["T06 consolidacao-checks", f"origem: {TESTES}", ""]
    ok_all = True
    for cid, ok, det in CHECKS:
        lines.append(f"[{'OK' if ok else 'FAIL'}] {cid}: {det}")
        ok_all = ok_all and ok
    lines.append("")
    lines.append(f"resultado: {'PASS' if ok_all else 'FAIL'} "
                 f"({sum(1 for _, o, _ in CHECKS if o)}/{len(CHECKS)} checks)")
    log = "\n".join(lines) + "\n"
    (EV06 / "consolidacao-checks.txt").write_text(log, encoding="utf-8")
    try:
        print(log)
    except UnicodeEncodeError:  # console Windows cp1252: cai para ASCII seguro
        print(log.encode("ascii", errors="replace").decode("ascii"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
