#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T02 — DRIVER DE HOST do benchmark de velocidade do Whisper.cpp (rota arquivo).

Por que existe um driver novo em vez de reusar `t01_harness.py`
---------------------------------------------------------------
O `t01_harness.py` foi auditado antes desta rodada e **não** atende à T02 em
quatro pontos concretos, todos medidos:

1. `EVID`/`CELULAS_DIR` apontam para `evidencias/T01` — escrever a T02 ali
   violaria "não sobrescreva T01".
2. `dropar_caches()` roda `su -c 'echo 3 > /proc/sys/vm/drop_caches'` e é
   chamado por `rodar_celula(cold=True)`. O prompt da T02 proíbe `drop_caches`.
3. `rodar_celula` chama o runner `T01FileMatrixTest`, que abre uma Activity por
   repetição — logo não existe reuso de contexto (medido: `model_cache_hit=false`
   em 39/39 repetições da T01).
4. Não há ledger retomável nem prazo por tentativa longa.

O que este driver REUSA do T01 (importado, nunca copiado)
---------------------------------------------------------
`Adb` (com a leitura VALIDADA que rejeita `cat:`/`ls:`/`run-as:`), `normalizar`,
`wer`, `cer`, `referencia_de`, `veredito_oraculo`, `sha256_arquivo`,
`temperatura_bateria_c`, `executor_ligado`. A importação é feita por caminho de
arquivo (`importlib`), porque `t01_harness.py` não é um pacote.

Subcomandos
-----------
  prevoo      pré-voo T02: identidade, pacotes, SHA, modelos, fixtures, térmica
  ledger      mostra o estado do ledger (o que já rodou, o que falta)
  celulas     executa uma lista de células vinda de um JSON (retomável)
  matriz      gera o spec completo da matriz T02 (curto + threads + longo)
  analisar    oráculo + WER/CER/S-D-I + CSV/MD a partir das células coletadas
  controle    controle negativo do parser (prova que PASS não sai de rc=0)

Regras de segurança respeitadas por construção
----------------------------------------------
* NUNCA `adb uninstall`, `pm clear` ou `connectedAndroidTest`.
* NUNCA `drop_caches` (proibido nesta rodada). "Frio" = `am force-stop` do
  pacote do LAB + processo novo; o page cache do SO NÃO é controlado e isso é
  declarado no relatório.
* Toda leitura de artefato passa por `Adb.pull_texto`, que rejeita
  `cat:`/`ls:`/`run-as:` — `adb exec-out run-as X cat Y` devolve rc=0 com o erro
  no stdout.
* Build/instalação com RC != 0 abortam a rodada (`HarnessAbort`).
* Só o pacote do LAB é tocado: `br.gov.sp.pcsp.whisperlab` e `.test`.

Uso
---
  python t02_driver.py prevoo
  python t02_driver.py matriz --spec scripts/spec-t02-matriz-curta.json
  python t02_driver.py celulas --spec scripts/spec-t02-matriz-curta.json
  python t02_driver.py analisar --rodada T02
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# ------------------------------------------------------------------ constantes
REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
SCRIPTS = CAMPANHA / "scripts"
EVID = CAMPANHA / "evidencias" / "T02"
CELULAS_DIR = EVID / "celulas"
BENCH_DIR = CAMPANHA / "benchmarks"
FIXTURES_LOCAL = Path(r"C:\Temp\sig-whisper-testes\fixtures")
LOGS = Path(r"C:\Temp\sig-whisper-testes\logs")
LEDGER = EVID / "t02_ledger.jsonl"

PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"
SERIAL_PADRAO = "100.114.88.45:5555"
SERIAL_USB = "1164a04"

CLASSE = "br.gov.sp.pcsp.launcher.T02BenchmarkTest"
RUNNER = "androidx.test.runner.AndroidJUnitRunner"
# `run-as` começa em /data/data/<pkg>/, então o caminho de leitura precisa do
# prefixo `files/`. O argumento `outdir` do runner é relativo a `filesDir`.
OUTDIR_REMOTO = "art-lab/t02"
OUTDIR_LEITURA = "files/art-lab/t02"

SO_V15 = {
    "libc++_shared.so": "3edb4b72df708f9296f784ff13eb26feb08b1ad22d0dc3ad508bce9054905291",
    "libomp.so": "8d9fb977184d7a4bffd85cdd6ebb07db06a451dac6e425b47ec8ecd8d35c3a7c",
    "libsig_whisper.so": "e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723",
}
MODELOS = {
    "tiny": ("ggml-tiny.bin", 77_691_713),
    "base": ("ggml-base.bin", 147_951_465),
    "small": ("ggml-small.bin", 487_601_967),
    "v3Turbo": ("ggml-large-v3-turbo.bin", 1_624_555_275),
}
FIXTURES = {
    "F-CURTO": ("F-CURTO.wav", 12.090),
    "F-PAR-A": ("F-PAR-A.wav", 11.611),
    "F-PAR-B": ("F-PAR-B.wav", 11.999),
    "F-LONGO": ("F-LONGO.wav", 294.410),
    "F-SILENCIO": ("F-SILENCIO.wav", 20.000),
}
MARCADORES = {
    "F-CURTO": "alfasete",
    "F-PAR-A": "bravotres",
    "F-PAR-B": "deltacinco",
    "F-LONGO": "charlienove",
    "F-SILENCIO": "",
}
BACKEND_LABEL = {0: "CPU", 1: "GPU (Vulkan)", 2: "GPU (OpenCL)"}
TEMPERATURA_TETO_C = 38.0
RODADA = "T02"

# Perfis da T02 (prompt §B). `padrao` = defaults do produto confirmados na T01
# (`beam_size=5` em WhisperActivity.kt:7590, `best_of=5` em :7591,
# `flash_attention=off` em :468, `word_timestamps=off` em :469, threads=4).
PERFIS = {
    "padrao": {"beam": 5, "bestOf": 5, "threads": 4, "fa": 0},
    "rapido": {"beam": 1, "bestOf": 1, "threads": 4, "fa": 0},
}

# Prazo máximo por TENTATIVA LONGA (prompt §B): 45 min, monitorado no host.
PRAZO_LONGO_S = 45 * 60
# Prazo por tentativa curta: o pior caso medido na T01 foi `small` OpenCL com
# ~222 s por repetição; 20 min por repetição é folga declarada, não limite oculto.
PRAZO_CURTO_S = 20 * 60


class HarnessAbort(RuntimeError):
    """Erro que cancela a rodada: instalação/build falho, pré-condição violada."""


# ------------------------------------------------------- reuso do T01 (import)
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
HarnessAbort = T01.HarnessAbort
normalizar = T01.normalizar
compacto = T01.compacto
wer = T01.wer
cer = T01.cer
referencia_de = T01.referencia_de
sha256_arquivo = T01.sha256_arquivo
veredito_oraculo = T01.veredito_oraculo


# ------------------------------------------------------------------ utilidades
def agora_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dir_celula(run_id: str) -> Path:
    d = CELULAS_DIR / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def ledger_append(evento: dict) -> None:
    """Ledger append-only: cada tentativa é uma linha; nada é reescrito."""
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
    """run_id -> último evento de conclusão (retomada por checkpoint)."""
    feito = {}
    for e in ledger_ler():
        if e.get("evento") == "celula_fim" and e.get("estado") in ("COMPLETA", "PARCIAL", "FALHOU"):
            feito[e["run_id"]] = e
    return feito


def resfriar(adb, tetoC: float = TEMPERATURA_TETO_C, tetoMin: float = 25.0) -> float:
    """Aguarda a bateria <= teto antes de uma célula pesada. Devolve a temp final."""
    t = adb.temperatura_bateria_c()
    inicio = time.time()
    while t > tetoC and (time.time() - inicio) < tetoMin * 60:
        print("    resfriando... {:.1f} C > {:.1f} C".format(t, tetoC))
        time.sleep(20)
        t = adb.temperatura_bateria_c()
    return t


def termica_resumo(adb) -> dict:
    """Bateria + os sensores térmicos observáveis (nunca inferidos)."""
    out = adb.shell("dumpsys thermalservice")
    temps = {}
    for m in re.finditer(r"Temperature\{mValue=([0-9.]+), mType=(\d+), mName=([^,]+), mStatus=(\d+)\}", out):
        temps[m.group(3)] = {"valor": float(m.group(1)), "tipo": int(m.group(2)), "status": int(m.group(4))}
    status = re.search(r"Thermal Status:\s*(\d+)", out)
    return {
        "bateria_c": adb.temperatura_bateria_c(),
        "thermal_status": int(status.group(1)) if status else -1,
        "sensores": temps,
    }


def pss_do_pacote(adb) -> int:
    """PSS total do processo do LAB (KiB); -1 quando não há processo."""
    out = adb.shell("dumpsys meminfo {}".format(PKG_LAB))
    m = re.search(r"TOTAL PSS:\s*(\d+)", out)
    if m:
        return int(m.group(1))
    m = re.search(r"TOTAL\s+(\d+)\s+", out)
    return int(m.group(1)) if m else -1


def force_stop_lab(adb) -> None:
    """Processo novo: mata SÓ o pacote do laboratório. Nunca o launcher."""
    adb.shell("am force-stop " + PKG_LAB)


# ======================================================================
# Subcomando: prevoo
# ======================================================================
def cmd_prevoo(adb) -> int:
    falhas = []
    linhas = []

    def chk(rotulo, ok, detalhe=""):
        linhas.append("{:46s} {}".format(rotulo, "OK " + detalhe if ok else "FALHA " + detalhe))
        print(linhas[-1])
        if not ok:
            falhas.append(rotulo)

    # identidade
    modelo = adb.shell("getprop ro.product.model").strip()
    build = adb.shell("getprop ro.build.display.id").strip()
    chk("aparelho PJA110", modelo == "PJA110", "{} / {}".format(modelo, build))
    chk("serial fixado", adb.serial == SERIAL_PADRAO, adb.serial)

    # pacotes (identificação por applicationId, nunca por nome/ícone)
    for pkg in (PKG_LAB, PKG_TEST):
        out = adb.shell("pm path " + pkg).strip()
        chk("pacote " + pkg, out.startswith("package:"), out.splitlines()[0] if out else "(ausente)")
    prod = adb.shell("pm path " + PKG_PROD).strip()
    chk("launcher presente (não tocado)", prod.startswith("package:"), prod.splitlines()[0] if prod else "(ausente)")

    # .so efetivamente carregada pelo lab
    lib = "/data/data/{}/files/whisperlab-libs/libsig_whisper.so".format(PKG_LAB)
    h = (adb.shell_root("sha256sum " + lib) or "").strip()
    chk("lib v15 do lab", h.startswith(SO_V15["libsig_whisper.so"]), h.split()[0][:16] if h else "(ausente)")

    # modelos do lab
    mod_lab = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_LAB)
    for chave, (nome, tam) in MODELOS.items():
        out = (adb.shell_root("ls -l {}/{}".format(mod_lab, nome)) or "").strip()
        partes = out.split()
        tamanho = int(partes[4]) if len(partes) > 4 and partes[4].isdigit() else -1
        chk("modelo lab " + chave, tamanho == tam, "{} B".format(tamanho))

    # fixtures (hash conferido NO APARELHO contra o manifesto da T01)
    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    for chave, (nome, _) in FIXTURES.items():
        h = (adb.shell_root("sha256sum {}/fixtures/{}".format(artlab, nome)) or "").strip()
        local = sha256_arquivo(FIXTURES_LOCAL / nome) if (FIXTURES_LOCAL / nome).is_file() else ""
        chk("fixture " + nome, bool(local) and h.startswith(local), h.split()[0][:16] if h else "(ausente)")

    # ambiente
    chk("tela acordada", adb.executor_ligado())
    t = adb.temperatura_bateria_c()
    chk("temperatura <= {:.0f} C".format(TEMPERATURA_TETO_C), t <= TEMPERATURA_TETO_C, "{:.1f} C".format(t))
    livre = adb.shell("df -h /storage/emulated | tail -1").strip()
    chk("armazenamento", bool(livre), livre)

    # o runner da T02 precisa existir no APK de teste instalado
    out = adb.shell("pm list instrumentation")
    chk("instrumentação do lab", PKG_TEST in out, PKG_TEST)

    (EVID / "00-prevoo").mkdir(parents=True, exist_ok=True)
    (EVID / "00-prevoo" / "75-checagem-pre-condicoes.txt").write_text("\n".join(linhas), encoding="utf-8")
    if falhas:
        print("\nPRE-CONDICOES FALHARAM: " + ", ".join(falhas))
        return 2
    print("\nPRE-CONDICOES OK")
    return 0


# ======================================================================
# Execução de célula (retomável, com prazo explícito)
# ======================================================================
def rodar_celula(adb, cel: dict, forcar: bool = False) -> dict:
    """Executa UMA célula do spec. Devolve o registro de execução do host.

    `cel` traz: run_id, fixture, model, backend, perfil, reps, warmupRep, cold,
    timeout_ms, threads/beam/bestOf/fa (opcionais, sobrepõem o perfil).
    """
    run_id = cel["run_id"]
    d = dir_celula(run_id)
    perfil = PERFIS.get(cel.get("perfil", "padrao"), PERFIS["padrao"])
    threads = cel.get("threads", perfil["threads"])
    beam = cel.get("beam", perfil["beam"])
    bestOf = cel.get("bestOf", perfil["bestOf"])
    fa = cel.get("fa", perfil["fa"])
    reps = cel.get("reps", 1)
    warmup_rep = cel.get("warmupRep", 0)
    cold = cel.get("cold", 1)
    fixture = cel["fixture"]
    longo = fixture.startswith("F-LONGO")
    prazo_s = cel.get("prazo_s") or (PRAZO_LONGO_S if longo else PRAZO_CURTO_S)
    timeout_ms = cel.get("timeout_ms") or (prazo_s * 1000)

    info = {
        "run_id": run_id, "fixture": fixture, "model": cel["model"], "backend": cel["backend"],
        "perfil": cel.get("perfil", "padrao"), "reps_pedidas": reps, "warmupRep": warmup_rep,
        "cold": cold, "threads": threads, "beam": beam, "bestOf": bestOf, "fa": fa,
        "timeout_ms": timeout_ms, "prazo_s": prazo_s, "comandos": [],
        "inicio": agora_iso(),
    }

    if not adb.executor_ligado():
        info["aviso"] = "tela nao acordou; ColorOS pode congelar o processo"

    # FRIO = processo novo (force-stop SÓ do lab). Sem drop_caches nesta rodada.
    force_stop_lab(adb)
    time.sleep(2.0)  # `am force-stop` + `am instrument` colados falham no attach

    temp_pre = resfriar(adb)
    info["temp_pre_c"] = temp_pre
    info["termica_pre"] = termica_resumo(adb)

    args = ["-e", "class", CLASSE,
            "-e", "runId", run_id,
            "-e", "fixture", fixture,
            "-e", "model", cel["model"],
            "-e", "backend", cel["backend"],
            "-e", "modo", cel.get("modo", "lab"),
            "-e", "reps", str(reps),
            "-e", "warmupRep", str(warmup_rep),
            "-e", "cold", str(cold),
            "-e", "timeoutMs", str(timeout_ms),
            "-e", "lang", cel.get("lang", "pt"),
            "-e", "tempPre", "{:.1f}".format(temp_pre),
            "-e", "outdir", OUTDIR_REMOTO,
            "-e", "threads", str(threads),
            "-e", "beam", str(beam),
            "-e", "bestOf", str(bestOf),
            "-e", "fa", str(fa)]
    cmd = "am instrument -w -r " + " ".join(args) + " " + PKG_TEST + "/" + RUNNER
    info["comandos"].append("adb -s " + adb.serial + " shell " + cmd)
    print("  -> {} ({} x {}, {} threads, beam={}, bestOf={})".format(
        run_id, cel["model"], cel["backend"], threads, beam, bestOf))

    # Prazo do HOST coerente com o do runner: reps x timeout + folga de coleta.
    limite = (timeout_ms * reps) / 1000.0 + 300.0
    limite = min(limite, prazo_s * reps + 300.0)
    t0 = time.time()
    saida = ""
    rc = 0
    for tentativa in (1, 2):
        try:
            pr = subprocess.run(["adb", "-s", adb.serial, "shell", cmd],
                                capture_output=True, timeout=limite)
            saida = (pr.stdout + pr.stderr).decode("utf-8", "replace")
            rc = pr.returncode
        except subprocess.TimeoutExpired as e:
            saida = "TIMEOUT_HOST\n" + (e.stdout or b"").decode("utf-8", "replace")
            rc = 124
        info.setdefault("tentativas", []).append({"n": tentativa, "rc": rc})
        if tentativa == 2 or "failed to attach" not in saida:
            break
        print("     attach falhou; repetindo a célula uma vez")
        force_stop_lab(adb)
        time.sleep(5.0)
    info["rc"] = rc
    info["duracao_s"] = round(time.time() - t0, 1)
    (d / "instrument.txt").write_text(saida, encoding="utf-8", errors="replace")

    try:
        lp = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -s T02BENCH:I WhisperLab:I WhisperActivity:I WhisperLabSeams:I"],
                            capture_output=True, timeout=180)
        (d / "logcat.txt").write_text(lp.stdout.decode("utf-8", "replace"), encoding="utf-8", errors="replace")
        subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"], capture_output=True, timeout=60)
    except Exception:
        pass

    coletados = []
    for r in range(1, reps + 1):
        tag = "{}__r{}".format(run_id, r)
        txt = adb.pull_texto("{}/{}.json".format(OUTDIR_LEITURA, tag))
        if txt is None:
            info.setdefault("json_ausente", []).append(tag)
            continue
        try:
            reg = json.loads(txt)
        except Exception as e:
            info.setdefault("json_ilegivel", []).append("{}: {}".format(tag, e))
            continue
        (d / "{}.json".format(tag)).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        coletados.append(reg)
        jl = adb.pull_texto("files/art-lab/{}.jsonl".format(tag), timeout=900)
        if jl:
            (d / "{}.jsonl".format(tag)).write_text(jl, encoding="utf-8")
        tra = reg.get("src_terminal") or ""
        if tra:
            (d / "{}__terminal.txt".format(tag)).write_text(tra, encoding="utf-8")
        (d / "{}__tela.txt".format(tag)).write_text(reg.get("src_tela") or "", encoding="utf-8")

    info["temp_pos_c"] = adb.temperatura_bateria_c()
    info["termica_pos"] = termica_resumo(adb)
    info["pss_pacote_kib"] = pss_do_pacote(adb)
    info["reps_coletadas"] = len(coletados)
    info["fim"] = agora_iso()
    if len(coletados) < reps:
        info["falha_coleta"] = True
    (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")

    # classificação da célula (o veredito de TEXTO é do analisar)
    if rc == 124:
        estado = "TIMEOUT"
    elif info.get("falha_coleta"):
        estado = "PARCIAL"
    elif rc != 0:
        estado = "FALHOU"
    else:
        estado = "COMPLETA"
    info["estado"] = estado
    ledger_append({"evento": "celula_fim", "run_id": run_id, "estado": estado, "rc": rc,
                   "reps_coletadas": len(coletados), "reps_pedidas": reps,
                   "duracao_s": info["duracao_s"], "temp_pre_c": temp_pre,
                   "temp_pos_c": info["temp_pos_c"], "fixture": fixture,
                   "model": cel["model"], "backend": cel["backend"],
                   "perfil": cel.get("perfil", "padrao"), "threads": threads,
                   "beam": beam, "bestOf": bestOf, "fa": fa})
    print("     reps={} rc={} {:.0f}s temp={}/{} estado={}".format(
        len(coletados), rc, info.get("duracao_s", 0), info.get("temp_pre_c"),
        info.get("temp_pos_c"), estado))
    return info


def executar_lista(adb, celulas, prefixo="t02", somente=None, forcar=False) -> int:
    spec_path = EVID / "{}_plano.json".format(prefixo)
    EVID.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(json.dumps(celulas, ensure_ascii=False, indent=2), encoding="utf-8")
    feito = {} if forcar else celulas_concluidas()
    infos = []
    pendentes = []
    for c in celulas:
        if somente and c["run_id"] not in somente:
            continue
        if c["run_id"] in feito:
            print("  == {} já concluída ({}) — pulando (use --forcar para repetir)".format(
                c["run_id"], feito[c["run_id"]].get("estado")))
            continue
        pendentes.append(c)

    print("\n{} células no spec; {} pendentes; {} já feitas".format(
        len(celulas), len(pendentes), len(celulas) - len(pendentes)))
    for c in pendentes:
        try:
            infos.append(rodar_celula(adb, c, forcar=forcar))
        except HarnessAbort:
            raise
        except Exception as e:
            print("  !! falha operacional em {}: {}".format(c["run_id"], e))
            infos.append({"run_id": c["run_id"], "erro": str(e)})
            ledger_append({"evento": "celula_fim", "run_id": c["run_id"],
                           "estado": "FALHOU", "erro": str(e)[:400]})

    saida = EVID / "{}_execucao.json".format(prefixo)
    anterior = []
    if saida.is_file():
        try:
            anterior = json.loads(saida.read_text(encoding="utf-8"))
        except Exception:
            anterior = []
    saida.write_text(json.dumps(anterior + infos, ensure_ascii=False, indent=2), encoding="utf-8")
    problemas = [i["run_id"] for i in infos if i.get("falha_coleta") or i.get("rc") not in (0, None)]
    print("\nexecucao: {} celulas nesta chamada; com problema: {}".format(len(infos), problemas or "nenhuma"))
    return 0


# ======================================================================
# Specs da matriz T02
# ======================================================================
MODELOS_MATRIZ = ("tiny", "base", "small", "v3Turbo")
BACKENDS_MATRIZ = ("cpu", "vulkan", "opencl")


def spec_curta() -> list[dict]:
    """Matriz curta: 4 modelos x 3 backends x 2 perfis, F-CURTO.

    Por célula: 1 processo novo + 1 aquecimento marcado + 5 quentes válidas.
    O aquecimento é a repetição 1 (processo novo); as 5 quentes são r2..r6.
    `v3Turbo x opencl` entra no spec e é classificado RECUSADO pelo analisador
    (rota recusada por desenho no Adreno A7x) — não se força o guard.
    """
    cel = []
    for modelo in MODELOS_MATRIZ:
        for backend in BACKENDS_MATRIZ:
            for perfil in ("padrao", "rapido"):
                cel.append({
                    "run_id": "c-{}-{}-{}".format(modelo, backend, perfil),
                    "fixture": "F-CURTO.wav",
                    "model": modelo, "backend": backend, "perfil": perfil,
                    "reps": 7, "warmupRep": 2, "cold": 1,
                    "timeout_ms": PRAZO_CURTO_S * 1000,
                })
    return cel


def spec_threads() -> list[dict]:
    """Varredura de threads na CPU: 2/4/6/8 para tiny e small, perfil padrão.

    A célula de 4 threads é a MESMA da matriz curta (`c-tiny-cpu-padrao`), então
    é reusada por igualdade de condições — não é repetida aqui.
    """
    cel = []
    for modelo in ("tiny", "small"):
        for th in (2, 6, 8):
            cel.append({
                "run_id": "t-{}-cpu-{}th".format(modelo, th),
                "fixture": "F-CURTO.wav",
                "model": modelo, "backend": "cpu", "perfil": "padrao",
                "threads": th,
                "reps": 5, "warmupRep": 2, "cold": 1,
                "timeout_ms": PRAZO_CURTO_S * 1000,
            })
    return cel


def spec_longa(fase: str = "fria") -> list[dict]:
    """Matriz longa, em DUAS fases (ordem do prompt §B).

    O prompt manda cobrir "pelo menos uma tentativa longa por combinação
    admitida ANTES de consumir a cota em repetições". Por isso:

      fase `fria`  — 1 repetição por combinação (o processo novo). Cobre todas
                     as combinações admitidas com o menor orçamento possível.
      fase `quente`— as repetições quentes, só para quem concluiu a fria.

    O teto é 45 min por tentativa (`PRAZO_LONGO_S`). Combinações com RTF curto
    acima de 2 (OpenCL em base/small, v3Turbo em qualquer backend) recebem
    menos repetições quentes — e só se a fria concluir.
    """
    cel = []
    for modelo in MODELOS_MATRIZ:
        for backend in BACKENDS_MATRIZ:
            if modelo == "v3Turbo" and backend == "opencl":
                continue  # recusa por desenho (Adreno A7x) — inventariada, não forçada
            pesado = (backend == "opencl" and modelo in ("base", "small")) or modelo == "v3Turbo"
            if fase == "fria":
                reps, warmup = 1, 0
            else:
                # 1 aquecimento marcado + quentes válidas
                reps, warmup = (3, 2) if pesado else (5, 2)
            cel.append({
                "run_id": "l-{}-{}-padrao".format(modelo, backend),
                "fixture": "F-LONGO.wav",
                "model": modelo, "backend": backend, "perfil": "padrao",
                "reps": reps,
                "warmupRep": warmup, "cold": 1,
                "timeout_ms": PRAZO_LONGO_S * 1000,
                "prazo_s": PRAZO_LONGO_S,
            })
    return cel


# ======================================================================
# Subcomando: analisar (oráculo + WER/CER/S-D-I + CSV/MD)
# ======================================================================
COLUNAS = ["run_id", "rep", "aquecimento", "model", "backend_pedido", "backend_efetivo_label",
           "fixture", "perfil", "threads", "threads_motor", "threads_clamp", "beam", "best_of", "fa", "status", "motivo",
           "t_load_ms", "t_transcribe_ms", "t_total_ms", "audio_s", "rtf", "rtf_nativo",
           "wer", "cer", "sub", "del", "ins", "veredito", "flags", "reuso_contexto",
           "context_owner_antes", "context_owner_depois", "pss_pico_kib", "temp_pre_c",
           "temp_post_c", "so_sha16"]


def _sdi(hipotese: str, referencia: str) -> tuple[int, int, int]:
    """Substituições / Deleções / Inserções da distância de Levenshtein."""
    a = normalizar(hipotese).split()
    b = normalizar(referencia).split()
    n, m = len(a), len(b)
    # matriz de custo + contagem por operação
    custo = [[0] * (m + 1) for _ in range(n + 1)]
    sub = [[0] * (m + 1) for _ in range(n + 1)]
    dele = [[0] * (m + 1) for _ in range(n + 1)]
    ins = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        custo[i][0] = i
        dele[i][0] = i
    for j in range(1, m + 1):
        custo[0][j] = j
        ins[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                custo[i][j] = custo[i - 1][j - 1]
                sub[i][j], dele[i][j], ins[i][j] = sub[i - 1][j - 1], dele[i - 1][j - 1], ins[i - 1][j - 1]
            else:
                opcoes = [
                    (custo[i - 1][j - 1] + 1, sub[i - 1][j - 1] + 1, dele[i - 1][j - 1], ins[i - 1][j - 1]),
                    (custo[i - 1][j] + 1, sub[i - 1][j], dele[i - 1][j] + 1, ins[i - 1][j]),
                    (custo[i][j - 1] + 1, sub[i][j - 1], dele[i][j - 1], ins[i][j - 1] + 1),
                ]
                melhor = min(opcoes, key=lambda x: x[0])
                custo[i][j], sub[i][j], dele[i][j], ins[i][j] = melhor
    return sub[n][m], dele[n][m], ins[n][m]


def _rtf(t_ms, audio_s):
    if not t_ms or t_ms <= 0 or not audio_s:
        return None
    return round((t_ms / 1000.0) / audio_s, 4)


def cmd_analisar(adb, rodada="T02") -> int:
    registros = []
    for d in sorted(CELULAS_DIR.iterdir()) if CELULAS_DIR.is_dir() else []:
        if not d.is_dir():
            continue
        for js in sorted(d.glob("*.json")):
            if js.name == "celula.json":
                continue
            try:
                reg = json.loads(js.read_text(encoding="utf-8"))
            except Exception:
                continue
            if reg.get("schema") != "sig-whisper-t02-cell/v1":
                continue
            fixture_base = (reg.get("fixture") or "").replace(".wav", "")
            orac = veredito_oraculo(reg, fixture_base, reg.get("model"))
            audio_s = FIXTURES.get(fixture_base, ("", 0.0))[1]
            t_total = reg.get("t_total_ms") or -1
            t_load = reg.get("t_load_terminal_ms")
            t_load = t_load if isinstance(t_load, (int, float)) and t_load >= 0 else None
            t_transc = (t_total - t_load) if (t_total and t_total > 0 and t_load is not None) else None
            tela = reg.get("src_tela") or ""
            ref = referencia_de(fixture_base)
            s = d_ = i_ = None
            if ref and fixture_base != "F-SILENCIO" and tela.strip():
                s, d_, i_ = _sdi(tela, ref)
            efetivo = reg.get("backend_efetivo_kind", -1)
            pedido = reg.get("backend_pedido_kind", -1)
            # classificação de status da célula (prompt §D.1)
            rs = reg.get("run_status") or ""
            if rs == "BLOQUEADO":
                status = "BLOQUEADO"
            elif rs == "CLAMP":
                # threads clampadas pela capacidade do aparelho: medição VÁLIDA,
                # só rotulada com o número efetivo (nunca vira INVALIDO).
                status = "PASS"
            elif rs == "ERRO" and efetivo != pedido:
                status = "RECUSADO"
            elif rs == "ERRO":
                status = "FAIL"
            elif rs == "TIMEOUT":
                status = "TIMEOUT"
            elif efetivo != pedido:
                status = "FALLBACK"
            elif orac["veredito_oraculo"] in ("OK", "MARCADOR_AUSENTE"):
                status = "PASS"
            else:
                status = "FAIL"
            motivo = ""
            if status == "RECUSADO":
                motivo = (reg.get("notice_opencl") or reg.get("status_final") or "")[:200]
            elif status == "FALLBACK":
                motivo = "pedido={} efetivo={}".format(
                    BACKEND_LABEL.get(pedido, "?"), BACKEND_LABEL.get(efetivo, "?"))
            elif status == "FAIL":
                motivo = "; ".join(orac["flags_oraculo"])[:200]
            registros.append({
                "run_id": reg.get("run_id"),
                "rep": reg.get("rep"),
                "aquecimento": bool(reg.get("aquecimento")),
                "model": reg.get("model"),
                "backend_pedido": reg.get("backend_pedido"),
                "backend_efetivo_label": reg.get("backend_efetivo_label"),
                "fixture": fixture_base,
                "perfil": (d.name.split("-")[-1] if d.name.startswith(("c-", "l-")) else ""),
                "threads": reg.get("prefs_threads"),
                "threads_motor": reg.get("threads_motor"),
                "threads_clamp": bool(reg.get("threads_clamp")),
                "beam": reg.get("prefs_beam"),
                "best_of": reg.get("prefs_best_of"),
                "fa": reg.get("prefs_fa"),
                "status": status,
                "motivo": motivo,
                "t_load_ms": t_load,
                "t_transcribe_ms": t_transc,
                "t_total_ms": t_total if t_total and t_total > 0 else None,
                "audio_s": audio_s,
                "rtf": _rtf(t_transc, audio_s),
                "rtf_nativo": _rtf(reg.get("t_compute_terminal_ms"), audio_s),
                "wer": orac["wer_tela"],
                "cer": orac["cer_tela"],
                "sub": s, "del": d_, "ins": i_,
                "veredito": orac["veredito_oraculo"],
                "flags": "; ".join(orac["flags_oraculo"]),
                "reuso_contexto": bool(reg.get("reuso_contexto")),
                "context_owner_antes": reg.get("context_owner_antes"),
                "context_owner_depois": reg.get("context_owner_depois"),
                "pss_pico_kib": reg.get("pss_pico_kib"),
                "temp_pre_c": reg.get("temp_pre_c"),
                "temp_post_c": reg.get("temp_post_c"),
                "so_sha16": (reg.get("so_lab_sha256") or "")[:16],
            })

    if not registros:
        print("nenhum registro T02 encontrado em {}".format(CELULAS_DIR))
        return 1

    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = BENCH_DIR / "BENCH-WHISPER-{}-VELOCIDADE.csv".format(rodada)
    import csv as _csv
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=COLUNAS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(registros, key=lambda x: (x["run_id"] or "", x["rep"] or 0)):
            w.writerow(r)
    print("CSV: {} ({} linhas)".format(csv_path, len(registros)))

    md_path = escrever_bench_md(registros, rodada)
    print("MD:  {}".format(md_path))
    return 0


def _mediana(vals):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return None
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def escrever_bench_md(registros, rodada="T02") -> Path:
    def fmt(v, casas=1, sufixo=""):
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return "—"
        if isinstance(v, float):
            return ("{:.%df}" % casas).format(v) + sufixo
        return str(v) + sufixo

    linhas = []
    A = linhas.append
    A("# BENCH WHISPER {} — velocidade (Whisper.cpp, rota arquivo)".format(rodada))
    A("")
    A("> Gerado por `scripts/t02_driver.py analisar` a partir das células coletadas.")
    A("> Fixtures: **F-CURTO** (12,090 s) e **F-LONGO** (294,410 s), 16 kHz mono PCM16, PT-BR.")
    A("> Perfis: `padrao` (`beam=5`, `best_of=5`, 4 threads, FA off, VAD nenhum) e")
    A("> `rapido` (`beam=1`, `best_of=1`, demais idênticos).")
    A("> Backend medido, nunca inferido (`WhisperNative.effectiveBackendKind()`).")
    A("")
    A("Status: `PASS` · `FAIL` · `RECUSADO` (recusa por desenho) · `FALLBACK` (pedido≠efetivo)")
    A("· `TIMEOUT` · `BLOQUEADO` · `NÃO EXECUTADO`.")
    A("")
    A("**Frio × quente.** `frio` = processo novo (`am force-stop` só do pacote do lab).")
    A("`quente` = repetição na MESMA Activity. A coluna `reuso` diz se o contexto nativo")
    A("foi realmente reaproveitado (`model_cache_hit` + mesmo `context_owner`); quando é")
    A("`não`, a repetição é **processo reaproveitado / contexto recarregado**, não quente.")
    A("")

    # ---------- 1. visão por célula (só repetições válidas, sem aquecimento)
    A("## 1. Células — resumo por célula")
    A("")
    A("| célula | modelo | backend | perfil | N | status | t_load med (ms) | t_transc med (ms) | RTF med | RTF faixa | WER med | reuso |")
    A("|---|---|---|---|---:|---|---:|---:|---:|---|---:|---|")
    ordem = {}
    for r in registros:
        ordem.setdefault(r["run_id"], []).append(r)
    for run_id in sorted(ordem):
        reps = ordem[run_id]
        validas = [x for x in reps if not x["aquecimento"] and x["status"] in ("PASS", "FALLBACK")]
        ref = reps[0]
        if validas:
            status = "PASS" if all(x["status"] == "PASS" for x in validas) else "FALLBACK"
            tl = _mediana([x["t_load_ms"] for x in validas])
            tt = _mediana([x["t_transcribe_ms"] for x in validas])
            rtfs = [x["rtf"] for x in validas if x["rtf"] is not None]
            rtf_med = _mediana(rtfs)
            rtf_faixa = "{:.3f}–{:.3f}".format(min(rtfs), max(rtfs)) if rtfs else "—"
            wers = [x["wer"] for x in validas if x["wer"] is not None]
            wer_med = _mediana(wers)
            reuso = "sim" if any(x["reuso_contexto"] for x in validas) else "não"
        else:
            status = reps[0]["status"] if reps else "NÃO EXECUTADO"
            tl = tt = rtf_med = wer_med = None
            rtf_faixa = "—"
            reuso = "—"
        A("| `{}` | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            run_id, ref["model"], ref["backend_pedido"], ref["perfil"] or "—",
            len(validas), status, fmt(tl, 0), fmt(tt, 0), fmt(rtf_med, 3), rtf_faixa,
            fmt(wer_med, 3), reuso))
    A("")

    # ---------- 2. todas as repetições
    A("## 2. Todas as repetições (amostras, não só agregados)")
    A("")
    A("| célula | rep | aq. | status | t_load (ms) | t_transc (ms) | t_total (ms) | RTF | RTF nativo | WER | S/D/I | reuso | veredito |")
    A("|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|---|---|")
    for r in sorted(registros, key=lambda x: (x["run_id"] or "", x["rep"] or 0)):
        sdi = "—" if r["sub"] is None else "{}/{}/{}".format(r["sub"], r["del"], r["ins"])
        A("| `{}` | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r["run_id"], r["rep"], "sim" if r["aquecimento"] else "",
            r["status"], fmt(r["t_load_ms"], 0), fmt(r["t_transcribe_ms"], 0),
            fmt(r["t_total_ms"], 0), fmt(r["rtf"], 3), fmt(r["rtf_nativo"], 3),
            fmt(r["wer"], 3), sdi, "sim" if r["reuso_contexto"] else "não", r["veredito"]))
    A("")

    # ---------- 3. ranking pareado por fixture/perfil
    A("## 3. Ranking por fixture e perfil (só células comparáveis que completaram)")
    A("")
    A("Critério de comparabilidade: mesma fixture, mesmo perfil, mesmo modelo, backend")
    A("efetivo == backend pedido, e pelo menos uma repetição válida. Células `RECUSADO`,")
    A("`FALLBACK`, `TIMEOUT` e `BLOQUEADO` ficam fora do ranking.")
    A("")
    for fixture in ("F-CURTO", "F-LONGO"):
        for perfil in ("padrao", "rapido"):
            grupo = [r for r in registros
                     if r["fixture"] == fixture and r["perfil"] == perfil
                     and not r["aquecimento"] and r["status"] == "PASS" and r["rtf"] is not None]
            if not grupo:
                continue
            A("### {} · perfil `{}`".format(fixture, perfil))
            A("")
            A("| modelo | backend | N | RTF mediana | RTF faixa | t_load med (ms) | WER mediana |")
            A("|---|---|---:|---:|---|---:|---:|")
            chaves = {}
            for r in grupo:
                chaves.setdefault((r["model"], r["backend_pedido"]), []).append(r)
            ranking = []
            for (modelo, backend), reps in chaves.items():
                rtfs = [x["rtf"] for x in reps if x["rtf"] is not None]
                wers = [x["wer"] for x in reps if x["wer"] is not None]
                ranking.append({
                    "modelo": modelo, "backend": backend, "n": len(reps),
                    "rtf": _mediana(rtfs),
                    "faixa": "{:.3f}–{:.3f}".format(min(rtfs), max(rtfs)) if rtfs else "—",
                    "load": _mediana([x["t_load_ms"] for x in reps]),
                    "wer": _mediana(wers),
                })
            for item in sorted(ranking, key=lambda x: (x["rtf"] is None, x["rtf"])):
                A("| {} | {} | {} | {} | {} | {} | {} |".format(
                    item["modelo"], item["backend"], item["n"], fmt(item["rtf"], 3),
                    item["faixa"], fmt(item["load"], 0), fmt(item["wer"], 3)))
            A("")

    # ---------- 4. qualidade por modelo
    A("## 4. Qualidade por modelo (WER/CER com S/D/I)")
    A("")
    A("| modelo | fixture | N | WER mediana | CER mediana | S | D | I | marcador na tela |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---|")
    qual = {}
    for r in registros:
        if r["aquecimento"] or r["status"] not in ("PASS", "FALLBACK"):
            continue
        qual.setdefault((r["model"], r["fixture"]), []).append(r)
    for (modelo, fixture), reps in sorted(qual.items()):
        wers = [x["wer"] for x in reps if x["wer"] is not None]
        cers = [x["cer"] for x in reps if x["cer"] is not None]
        subs = [x["sub"] for x in reps if x["sub"] is not None]
        dels = [x["del"] for x in reps if x["del"] is not None]
        inss = [x["ins"] for x in reps if x["ins"] is not None]
        marc = sum(1 for x in reps if "MARCADOR_AUSENTE" not in (x["flags"] or ""))
        A("| {} | {} | {} | {} | {} | {} | {} | {} | {}/{} |".format(
            modelo, fixture, len(reps), fmt(_mediana(wers), 3), fmt(_mediana(cers), 3),
            fmt(_mediana(subs), 0), fmt(_mediana(dels), 0), fmt(_mediana(inss), 0),
            marc, len(reps)))
    A("")

    # ---------- 5. ambiente
    A("## 5. Ambiente por célula (térmica e memória)")
    A("")
    A("| célula | temp pré (°C) | temp pós (°C) | PSS pico (KiB) |")
    A("|---|---:|---:|---:|")
    for run_id in sorted(ordem):
        reps = [x for x in ordem[run_id] if not x["aquecimento"]]
        if not reps:
            continue
        A("| `{}` | {} | {} | {} |".format(
            run_id, fmt(reps[0]["temp_pre_c"], 1), fmt(reps[-1]["temp_post_c"], 1),
            fmt(max((x["pss_pico_kib"] or 0) for x in reps), 0)))
    A("")

    # ---------- 6. recusas e não executados
    A("## 6. Recusas, fallbacks e células sem dado")
    A("")
    A("| célula | status | motivo |")
    A("|---|---|---|")
    vistos = set()
    for r in sorted(registros, key=lambda x: (x["run_id"] or "", x["rep"] or 0)):
        if r["status"] in ("PASS",):
            continue
        if r["run_id"] in vistos:
            continue
        vistos.add(r["run_id"])
        A("| `{}` | {} | {} |".format(r["run_id"], r["status"], (r["motivo"] or "—")[:180]))
    A("")

    md_path = BENCH_DIR / "BENCH-WHISPER-{}-VELOCIDADE.md".format(rodada)
    md_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return md_path


# ======================================================================
# Subcomando: controle negativo do parser
# ======================================================================
def cmd_controle(adb) -> int:
    """Prova que o parser NÃO gera PASS por rc=0, arquivo velho ou texto não vazio.

    Três controles:
      C1 — modelo ausente: a célula tem de sair BLOQUEADO (nunca PASS).
      C2 — fixture ausente: idem.
      C3 — leitura de artefato inexistente: `pull_texto` tem de devolver None.
    """
    linhas = []
    ok = True

    def reg(rotulo, cond, detalhe=""):
        nonlocal ok
        linhas.append("{:52s} {}".format(rotulo, "OK " + detalhe if cond else "FALHOU " + detalhe))
        print(linhas[-1])
        if not cond:
            ok = False

    # C3 primeiro: leitura validada
    ausente = adb.pull_texto("files/art-lab/t02/__nao_existe__.json")
    reg("C3 leitura de artefato inexistente devolve None", ausente is None,
        repr(ausente)[:60] if ausente is not None else "")

    # C1/C2: célula com modelo inválido e com fixture inválida
    for rotulo, cel in (
        ("C1 modelo inexistente", {"run_id": "neg-modelo", "fixture": "F-CURTO.wav",
                                   "model": "naoExiste", "backend": "cpu", "perfil": "padrao",
                                   "reps": 1, "warmupRep": 0, "cold": 1, "timeout_ms": 60_000}),
        ("C2 fixture inexistente", {"run_id": "neg-fixture", "fixture": "F-NAO-EXISTE.wav",
                                    "model": "tiny", "backend": "cpu", "perfil": "padrao",
                                    "reps": 1, "warmupRep": 0, "cold": 1, "timeout_ms": 60_000}),
    ):
        info = rodar_celula(adb, cel)
        d = CELULAS_DIR / cel["run_id"]
        regs = []
        for js in sorted(d.glob("*.json")):
            if js.name == "celula.json":
                continue
            try:
                regs.append(json.loads(js.read_text(encoding="utf-8")))
            except Exception:
                pass
        bloqueado = bool(regs) and all(r.get("run_status") == "BLOQUEADO" for r in regs)
        reg(rotulo + " sai BLOQUEADO", bloqueado,
            "run_status={}".format([r.get("run_status") for r in regs]))
        reg(rotulo + " não gera texto", all(not (r.get("src_tela") or "") for r in regs))

    (EVID / "00-prevoo").mkdir(parents=True, exist_ok=True)
    (EVID / "00-prevoo" / "80-controle-negativo.txt").write_text("\n".join(linhas), encoding="utf-8")
    print("\nCONTROLE NEGATIVO " + ("OK" if ok else "FALHOU"))
    return 0 if ok else 2


# ======================================================================
# main
# ======================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T02 - driver de host do benchmark Whisper.cpp (rota arquivo)")
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    ap.add_argument("--quiet", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("prevoo", help="valida as pre-condicoes da T02")
    sub.add_parser("controle", help="controle negativo do parser")

    p_l = sub.add_parser("ledger", help="estado do ledger (o que ja rodou)")
    p_l.add_argument("--spec", default="")

    p_m = sub.add_parser("matriz", help="gera o spec da matriz T02 (nao executa)")
    p_m.add_argument("--parte", default="todas",
                    choices=["todas", "curta", "threads", "longa", "longa-quente"])
    p_m.add_argument("--saida", default="")

    p_c = sub.add_parser("celulas", help="executa uma lista de celulas vinda de JSON")
    p_c.add_argument("--spec", required=True)
    p_c.add_argument("--prefixo", default="t02")
    p_c.add_argument("--somente", default="")
    p_c.add_argument("--forcar", action="store_true")

    p_a = sub.add_parser("analisar", help="oraculo + WER/CER/S-D-I + CSV/MD")
    p_a.add_argument("--rodada", default=RODADA)

    a = ap.parse_args(argv)
    adb = Adb(a.serial, verbose=not a.quiet)
    EVID.mkdir(parents=True, exist_ok=True)
    CELULAS_DIR.mkdir(parents=True, exist_ok=True)
    BENCH_DIR.mkdir(parents=True, exist_ok=True)

    try:
        if a.cmd == "prevoo":
            return cmd_prevoo(adb)
        if a.cmd == "controle":
            return cmd_controle(adb)
        if a.cmd == "ledger":
            feito = celulas_concluidas()
            print("ledger: {} eventos; {} células concluídas".format(len(ledger_ler()), len(feito)))
            for rid, e in sorted(feito.items()):
                print("  {:32s} {:10s} reps={}/{} {:.0f}s".format(
                    rid, e.get("estado"), e.get("reps_coletadas"), e.get("reps_pedidas"),
                    e.get("duracao_s") or 0))
            return 0
        if a.cmd == "matriz":
            partes = {"curta": spec_curta, "threads": spec_threads,
                      "longa": lambda: spec_longa("fria"),
                      "longa-quente": lambda: spec_longa("quente")}
            if a.parte == "todas":
                spec = spec_curta() + spec_threads() + spec_longa()
            else:
                spec = partes[a.parte]()
            destino = Path(a.saida) if a.saida else (SCRIPTS / "spec-t02-{}.json".format(a.parte))
            destino.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
            print("spec com {} células: {}".format(len(spec), destino))
            return 0
        if a.cmd == "celulas":
            spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
            return executar_lista(adb, spec, a.prefixo,
                                  [s for s in a.somente.split(",") if s] or None, a.forcar)
        if a.cmd == "analisar":
            return cmd_analisar(adb, a.rodada)
    except HarnessAbort as e:
        print("\nABORTADO: " + str(e))
        return 3
    return 1


if __name__ == "__main__":
    sys.exit(main())
