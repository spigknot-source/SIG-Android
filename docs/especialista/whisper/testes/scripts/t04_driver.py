#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T04 — DRIVER DE HOST da bateria branco+vermelho (Whisper.cpp, plano §6.4).

Subcomandos:
  prevoo      verifica aparelho/bateria/temp/lib/modelos/fixtures/instrumentação
  celulas     executa as células de spec-t04-*.json (retomável por ledger),
              com logcat filtrado + pull de JSON/amostras/JSONL por rep
  analisar    chama t04_analisar.py (tabelas geradas do JSON/JSONL, nunca à mão)

Regras (prompt T04 §0, valem do início ao fim):
 * NUNCA adb uninstall / pm clear / connectedAndroidTest contra o launcher.
 * Só instrumenta br.gov.sp.pcsp.whisperlab / .test; só `adb install -r` no .test.
 * Zero edição de produção; zero commit/push; zero publicação.
 * Evidências só em evidencias/T04/ (+ manifesto próprio).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
SCRIPTS = CAMPANHA / "scripts"
EVID = CAMPANHA / "evidencias" / "T04"
CELULAS_DIR = EVID / "celulas"
RODADA = "T04"

PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"
SERIAL_PADRAO = "100.114.88.45:5555"

CLASSE = "br.gov.sp.pcsp.launcher.T04LiveTest"
RUNNER = "androidx.test.runner.AndroidJUnitRunner"
OUTDIR_REMOTO = "art-lab/t04"
OUTDIR_LEITURA = "files/art-lab/t04"
LEDGER = EVID / "t04_ledger.jsonl"

SO_SHA16 = "e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723"
MODELOS = {
    "tiny": ("ggml-tiny.bin", 77_691_713),
    "base": ("ggml-base.bin", 147_951_465),
    "small": ("ggml-small.bin", 487_601_967),
    "v3Turbo": ("ggml-large-v3-turbo.bin", 1_624_555_275),
}
PCMS_ESPERADOS = {
    "c1_75s.pcm": "92f51b9149e29d82",
    "F-LIVE-C2.pcm": "6a3e1ec84c80726d",
    "F-LIVE-C3.pcm": "542b7013f31cb1fca",
    "F-LIVE-C4.pcm": "a0540b1d2e8727086",
    "F-LIVE-C5.pcm": "d8c33a2cb82592256",
    "F-LONGO.pcm": "8dfff66e5d368a204",
    "F-CURTO.pcm": None,
    "F-PAR-A.pcm": None,
    "F-PAR-B.pcm": None,
}
BATERIA_MIN = 50
TEMPERATURA_TETO_C = 38.0


class HarnessAbort(RuntimeError):
    """Erro que cancela a rodada: pré-condição violada."""


def _carregar_t01():
    caminho = SCRIPTS / "t01_harness.py"
    if not caminho.is_file():
        raise HarnessAbort("t01_harness.py não encontrado em {}".format(caminho))
    spec = importlib.util.spec_from_file_location("t01_harness", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T01 = _carregar_t01()
Adb = T01.Adb


def agora_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dir_celula(run_id: str) -> Path:
    d = CELULAS_DIR / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def ledger_append(evento: dict) -> None:
    EVID.mkdir(parents=True, exist_ok=True)
    evento = dict(evento)
    evento.setdefault("ts", agora_iso())
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


def ledger_ler() -> list[dict]:
    if not LEDGER.is_file():
        return []
    saida = []
    for linha in LEDGER.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            saida.append(json.loads(linha))
        except Exception:
            continue
    return saida


def celulas_concluidas() -> dict[str, dict]:
    feito = {}
    for e in ledger_ler():
        if e.get("evento") == "celula_fim" and e.get("estado") in ("COMPLETA", "PARCIAL", "FALHOU", "BLOQUEADO"):
            feito[e["run_id"]] = e
    return feito


def resfriar(adb, tetoC: float = TEMPERATURA_TETO_C, tetoMin: float = 25.0) -> float:
    t = adb.temperatura_bateria_c()
    inicio = time.time()
    while t > tetoC and (time.time() - inicio) < tetoMin * 60:
        print("    resfriando... {:.1f} C > {:.1f} C".format(t, tetoC))
        time.sleep(20)
        t = adb.temperatura_bateria_c()
    return t


def termica_resumo(adb) -> dict:
    import re
    out = adb.shell("dumpsys thermalservice")
    temps = {}
    for m in re.finditer(r"Temperature\{mValue=([0-9.]+), mType=(\d+), mName=([^,]+), mStatus=(\d+)\}", out):
        temps[m.group(3)] = {"valor": float(m.group(1)), "tipo": int(m.group(2)), "status": int(m.group(4))}
    status = re.search(r"Thermal Status:\s*(\d+)", out)
    skin = [v["valor"] for k, v in temps.items() if k == "skin"]
    return {
        "bateria_c": adb.temperatura_bateria_c(),
        "skin_c": skin,
        "thermal_status": int(status.group(1)) if status else -1,
    }


def pss_do_pacote(adb) -> int:
    import re
    out = adb.shell("dumpsys meminfo {}".format(PKG_LAB))
    m = re.search(r"TOTAL PSS:\s*(\d+)", out)
    return int(m.group(1)) if m else -1


def force_stop_lab(adb) -> None:
    # T04: derrubar também o .test — um processo de instrumentação obsoleto
    # (sobrevive ao force-stop do lab) é reaproveitado pelo `am instrument`
    # seguinte e a célula trava antes da 1ª amostra (medido na b0-tiny-vk-c5).
    adb.shell("am force-stop " + PKG_LAB)
    adb.shell("am force-stop " + PKG_TEST)


# ======================================================================
# Subcomando: prevoo
# ======================================================================
def cmd_prevoo(adb) -> int:
    falhas = []
    linhas = []

    def chk(rotulo, ok, detalhe=""):
        linhas.append("{:44s} {}".format(rotulo, "OK " + detalhe if ok else "FALHA " + detalhe))
        print(linhas[-1])
        if not ok:
            falhas.append(rotulo)

    import re
    modelo = adb.shell("getprop ro.product.model").strip()
    chk("aparelho PJA110", modelo == "PJA110", modelo)
    chk("serial fixado", adb.serial == SERIAL_PADRAO, adb.serial)
    bat = adb.shell("dumpsys battery")
    nivel = re.search(r"level:\s*(\d+)", bat)
    pct = int(nivel.group(1)) if nivel else -1
    chk("bateria >= {}%".format(BATERIA_MIN), pct >= BATERIA_MIN, "{}%".format(pct))
    for pkg in (PKG_LAB, PKG_TEST):
        out = adb.shell("pm path " + pkg).strip()
        chk("pacote " + pkg, out.startswith("package:"), out.splitlines()[0] if out else "(ausente)")
    prod = adb.shell("pm path " + PKG_PROD).strip()
    chk("launcher presente (não tocado)", prod.startswith("package:"), prod.splitlines()[0] if prod else "(ausente)")
    lib = "/data/data/{}/files/whisperlab-libs/libsig_whisper.so".format(PKG_LAB)
    h = (adb.shell_root("sha256sum " + lib) or "").strip()
    chk("lib v15 do lab", h.startswith(SO_SHA16), h.split()[0][:16] if h else "(ausente)")
    mod_lab = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_LAB)
    for chave, (nome, tam) in MODELOS.items():
        out = (adb.shell_root("ls -l {}/{}".format(mod_lab, nome)) or "").strip()
        partes = out.split()
        tamanho = int(partes[4]) if len(partes) > 4 and partes[4].isdigit() else -1
        chk("modelo lab " + chave, tamanho == tam, "{} B".format(tamanho))
    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    for pcm, sha16 in PCMS_ESPERADOS.items():
        h = (adb.shell_root("sha256sum {}/pcm/{}".format(artlab, pcm)) or "").strip()
        if sha16:
            chk("pcm " + pcm, h.startswith(sha16), h.split()[0][:16] if h else "(ausente)")
        else:
            chk("pcm " + pcm, bool(h) and "No such" not in h, h.split()[0][:16] if h else "(ausente)")
    t = adb.temperatura_bateria_c()
    chk("temperatura bateria <= {:.0f} C".format(TEMPERATURA_TETO_C), t <= TEMPERATURA_TETO_C, "{:.1f} C".format(t))
    term = termica_resumo(adb)
    skins = term.get("skin_c") or []
    chk("temperatura skin <= {:.0f} C".format(TEMPERATURA_TETO_C),
        all(s <= TEMPERATURA_TETO_C for s in skins),
        ", ".join("{:.1f}".format(s) for s in skins) if skins else "(sem skin)")
    chk("instrumentação do lab", PKG_TEST in adb.shell("pm list instrumentation"), PKG_TEST)
    (EVID / "00-prevoo").mkdir(parents=True, exist_ok=True)
    if falhas:
        print("\nPRE-CONDICOES FALHARAM: " + ", ".join(falhas))
        return 2
    print("\nPRE-CONDICOES OK")
    return 0


# ======================================================================
# Execução de célula
# ======================================================================
def rodar_celula(adb, cel: dict, forcar: bool = False) -> dict:
    run_id = cel["run_id"]
    cena = cel.get("cena", "LIVE")
    reps = cel.get("reps", 1)
    d = dir_celula(run_id)
    extras = dict(cel.get("extras", {}))
    timeout_ms = cel.get("timeout_ms", 300_000)

    info = {
        "run_id": run_id, "cena": cena, "reps_pedidas": reps,
        "extras": extras, "timeout_ms": timeout_ms,
        "comandos": [], "inicio": agora_iso(),
    }
    force_stop_lab(adb)
    time.sleep(2.0)
    # Limpeza pré-célula no aparelho (T04): arquivos obsoletos de execução
    # anterior/orfã com o mesmo tag jamais podem mascarar FALHA como COMPLETA.
    try:
        adb.shell("run-as {} rm -f files/art-lab/t04/{}__* files/art-lab/{}__*.jsonl".format(
            PKG_LAB, run_id, run_id))
    except Exception:
        pass
    temp_pre = resfriar(adb)
    info["temp_pre_c"] = temp_pre
    info["termica_pre"] = termica_resumo(adb)
    info["pss_pre_kib"] = pss_do_pacote(adb)

    args = ["-e", "class", CLASSE,
            "-e", "runId", run_id,
            "-e", "cena", cena,
            "-e", "reps", str(reps),
            "-e", "timeoutMs", str(timeout_ms),
            "-e", "outdir", OUTDIR_REMOTO]
    for k, v in extras.items():
        if str(v) == "":
            continue  # `am instrument` desalinharia o componente com valor vazio
        args += ["-e", k, str(v)]
    cmd = "am instrument -w -r " + " ".join(args) + " " + PKG_TEST + "/" + RUNNER
    info["comandos"].append("adb -s " + adb.serial + " shell " + cmd)

    # logcat filtrado pós-célula (estilo T03): sem spam `WhisperLab:C3`
    # (clock_feed vai ao JSONL; no logcat só o necessário: contadores,
    # attemptRequest e vereditos). `-d` após o fim; `-c` depois.
    #
    # Watchdog de inicialização (T04): o `am instrument` já travou 2× sem
    # spawnar o teste (sem parcial no aparelho após 15–20 min). O Popen é
    # observado: se o parcial da rep 1 não aparecer em 240 s, mata-se o
    # cliente, faz force-stop duplo e tenta 1× de novo; nova trava = FALHOU.
    limite = timeout_ms * reps / 1000.0 + 420.0
    STARTUP_TETO_S = 240.0
    tag_r1 = "{}__{}__r1__parcial.json".format(run_id, cena)
    t0 = time.time()
    saida = ""
    rc = 0
    for tentativa in (1, 2):
        t_tent = time.time()
        proc = subprocess.Popen(["adb", "-s", adb.serial, "shell", cmd],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        nasceu = False
        # Fase 1: o parcial da rep 1 prova que o teste despachou.
        while time.time() - t_tent < STARTUP_TETO_S:
            if proc.poll() is not None:
                break  # terminou cedo (erro rápido) — recolhe abaixo
            try:
                # `test -f` (nunca `ls`): a mensagem de erro do `ls` contém o
                # próprio nome e um `in` de substring a validaria sem o arquivo
                # existir (medido na v-turbo-vk-c1).
                presente = adb.shell(
                    "run-as {} sh -c 'test -f {}/{} && echo SIM'".format(PKG_LAB, OUTDIR_LEITURA, tag_r1))
            except Exception:
                presente = ""
            if "SIM" in (presente or ""):
                nasceu = True
                break
            time.sleep(10)
        if not nasceu and proc.poll() is None:
            # Despacho travou (2º caso na T04): mata o cliente e tenta de novo.
            proc.kill()
            try:
                out, _ = proc.communicate(timeout=60)
                saida = "TRAVAMENTO_NO_DESPACHO\n" + (out or b"").decode("utf-8", "replace")
            except Exception:
                saida = "TRAVAMENTO_NO_DESPACHO\n"
            rc = 125
        else:
            # Despachou (ou falhou rápido): espera o fim com o teto global.
            try:
                out, _ = proc.communicate(timeout=max(60.0, limite - (time.time() - t0)))
                saida = (out or b"").decode("utf-8", "replace")
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate(timeout=60)
                saida = "TIMEOUT_HOST\n" + (out or b"").decode("utf-8", "replace")
                rc = 124
        info.setdefault("tentativas", []).append({"n": tentativa, "rc": rc})
        if tentativa == 2 or ("failed to attach" not in saida and rc != 125):
            break
        print("     despacho travou/attach falhou; limpando e repetindo uma vez")
        force_stop_lab(adb)
        time.sleep(5.0)
        try:
            subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"],
                           capture_output=True, timeout=60)
        except Exception:
            pass
    info["duracao_s"] = round(time.time() - t0, 1)
    info["rc"] = rc
    (d / "instrument.txt").write_text(saida, encoding="utf-8", errors="replace")
    try:
        lp = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -v threadtime WhisperActivity:I WhisperLabSeams:I T04LIVE:I *:S"],
                            capture_output=True, timeout=180)
        (d / "logcat.txt").write_bytes(lp.stdout or b"")
        subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"],
                       capture_output=True, timeout=60)
    except Exception:
        pass
    info["termica_pos"] = termica_resumo(adb)
    info["temp_pos_c"] = info["termica_pos"].get("bateria_c", -1)
    info["pss_pos_kib"] = pss_do_pacote(adb)

    coletados = 0
    for r in range(1, reps + 1):
        tag = "{}__{}__r{}".format(run_id, cena, r)
        for sufixo in (".json", "__parcial.json", "__amostras.jsonl"):
            txt = adb.pull_texto("{}/{}{}".format(OUTDIR_LEITURA, tag, sufixo), timeout=300)
            if txt is None:
                if sufixo == ".json":
                    info.setdefault("json_ausente", []).append(tag)
                continue
            (d / (tag + sufixo)).write_text(txt, encoding="utf-8")
            if sufixo == ".json":
                coletados += 1
        jl = adb.pull_texto("files/art-lab/{}.jsonl".format(tag), timeout=600)
        if jl:
            (d / (tag + ".jsonl")).write_text(jl, encoding="utf-8")
        else:
            info.setdefault("jsonl_ausente", []).append(tag)
    info["reps_coletadas"] = coletados
    info["fim"] = agora_iso()
    if coletados >= reps:
        info["estado"] = "COMPLETA"
    elif coletados > 0:
        info["estado"] = "PARCIAL"
    else:
        info["estado"] = "FALHOU"
    (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def carregar_specs() -> list[dict]:
    specs = []
    for p in sorted(SCRIPTS.glob("spec-t04-*.json")):
        try:
            dados = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            print("spec inválido {}: {}".format(p.name, e))
            continue
        celulas = dados if isinstance(dados, list) else dados.get("celulas", [])
        for c in celulas:
            c["_spec"] = p.name
        specs.extend(celulas)
    return specs


def cmd_celulas(adb, somente=None, forcar=False) -> int:
    specs = carregar_specs()
    if somente:
        specs = [c for c in specs if c["run_id"] in somente]
    if not specs:
        print("nenhuma célula nos specs")
        return 2
    feitas = celulas_concluidas()
    rc = 0
    for cel in specs:
        rid = cel["run_id"]
        if rid in feitas and not forcar:
            print("[{}] já {} — pulando".format(rid, feitas[rid].get("estado")))
            continue
        print("[{}] cena={} model={} backend={} strategy={} pcm={} reps={}".format(
            rid, cel.get("cena"), cel.get("extras", {}).get("model"),
            cel.get("extras", {}).get("backend"), cel.get("extras", {}).get("strategy"),
            cel.get("extras", {}).get("pcm"), cel.get("reps")))
        try:
            info = rodar_celula(adb, cel, forcar=forcar)
        except Exception as e:
            print("  ERRO host: {}".format(str(e)[:300]))
            ledger_append({"evento": "celula_fim", "run_id": rid, "estado": "FALHOU",
                           "erro": str(e)[:300]})
            rc = 2
            continue
        print("  -> {} em {:.0f}s (rc={})".format(info.get("estado"), info.get("duracao_s", 0), info.get("rc")))
        ledger_append({"evento": "celula_fim", "run_id": rid, "estado": info.get("estado"),
                       "duracao_s": info.get("duracao_s"), "rc": info.get("rc"),
                       "spec": cel.get("_spec")})
        if info.get("estado") == "FALHOU":
            rc = 2
    return rc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prevoo")
    p_cel = sub.add_parser("celulas")
    p_cel.add_argument("--somente", nargs="*", default=None)
    p_cel.add_argument("--forcar", action="store_true")
    sub.add_parser("analisar")
    a = ap.parse_args()
    adb = Adb(a.serial)
    if a.cmd == "prevoo":
        return cmd_prevoo(adb)
    if a.cmd == "celulas":
        return cmd_celulas(adb, somente=a.somente, forcar=a.forcar)
    if a.cmd == "analisar":
        import runpy
        runpy.run_path(str(SCRIPTS / "t04_analisar.py"), run_name="__main__")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
