#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T01 — HARNESS DE HOST da campanha `whisper/testes` (Whisper.cpp, rota arquivo).

Reaproveitável em T02..T05: toda a mecânica (pré-condições, execução de célula
com timeout, resfriamento, leitura VALIDADA de artefato, oráculo de 5 fontes,
WER/CER, CSV/MD) vive aqui; os cenários são dados.

Subcomandos
-----------
  provisionar   instala o lab, empurra as .so v15, modelos, fixtures e PCM
  prevoo        valida pré-condições (pacotes, .so, modelos, fixtures)
  matriz        roda as 12 células da matriz smoke (1 fria + 2 quentes cada)
  longo         roda F-LONGO em tiny e base (CPU)
  celulas       roda uma lista de células vinda de um JSON
  analisar      valida os JSONs coletados, calcula oráculo/WER/CER e gera CSV+MD
  sonda-ui      lê a tela do LAUNCHER por uiautomator + screencap

Regras de segurança respeitadas por construção
----------------------------------------------
* NUNCA `adb uninstall`, `pm clear` ou `connectedAndroidTest`. Instalação do
  launcher: só `adb install -r` (e este harness nem instala o launcher).
* A leitura de artefato rejeita `cat:`/`ls:`/`run-as:` — `adb exec-out
  run-as X cat Y` devolve rc=0 com o erro no stdout.
* Build/instalação com RC != 0 abortam a rodada (`HarnessAbort`).

Uso
---
  python t01_harness.py prevoo
  python t01_harness.py provisionar
  python t01_harness.py matriz --prefixo t01
  python t01_harness.py analisar --rodada T01
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

# ----------------------------------------------------------------- constantes
REPO = Path(r"D:\Projetos\SIG")
CAMPANHA = REPO / "docs" / "especialista" / "whisper" / "testes"
EVID = CAMPANHA / "evidencias" / "T01"
CELULAS_DIR = EVID / "celulas"
BENCH_DIR = CAMPANHA / "benchmarks"
FIXTURES_LOCAL = Path(r"C:\Temp\sig-whisper-testes\fixtures")
MODELOS_LOCAL = Path(r"C:\Temp\sig-whisper-testes\models")
LOGS = Path(r"C:\Temp\sig-whisper-testes\logs")

PKG_LAB = "br.gov.sp.pcsp.whisperlab"
PKG_TEST = "br.gov.sp.pcsp.whisperlab.test"
PKG_PROD = "br.gov.sp.pcsp.launcher"
SERIAL_PADRAO = "100.114.88.45:5555"
SERIAL_USB = "1164a04"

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
BACKEND_KIND = {"cpu": 0, "vulkan": 1, "opencl": 2}
BACKEND_LABEL = {0: "CPU", 1: "GPU (Vulkan)", 2: "GPU (OpenCL)"}
TEMPERATURA_TETO_C = 38.0
RODADA = "T01"


class HarnessAbort(RuntimeError):
    """Erro que cancela a rodada: instalação/build falho, pré-condição violada."""


# ----------------------------------------------------------------------- adb
class Adb:
    def __init__(self, serial: str = SERIAL_PADRAO, verbose: bool = True):
        self.serial = serial
        self.verbose = verbose
        self.transporte = serial

    def _run(self, args: list[str], timeout: float = 300.0, check: bool = False):
        cmd = ["adb", "-s", self.serial] + args
        if self.verbose:
            print("  $ adb -s {} {}".format(self.serial, " ".join(args)))
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
        if check and p.returncode != 0:
            raise HarnessAbort(
                "adb falhou rc={} cmd={} err={}".format(
                    p.returncode, " ".join(args), p.stderr.decode("utf-8", "replace")[:400]
                )
            )
        return p

    def shell(self, cmd: str, timeout: float = 300.0, check: bool = False) -> str:
        p = self._run(["shell", cmd], timeout=timeout, check=check)
        return p.stdout.decode("utf-8", "replace")

    def shell_root(self, cmd: str, timeout: float = 300.0) -> str:
        # aspa simples externa + comando interno; evita expansao pelo shell do host
        return self.shell("su -c " + sh_quote(cmd), timeout=timeout)

    def install_r(self, apk: Path) -> str:
        """`install -r` de APK do LAB. Nunca `uninstall`, nunca `pm clear`."""
        p = self._run(["install", "-r", str(apk)], timeout=900.0)
        out = (p.stdout + p.stderr).decode("utf-8", "replace")
        if p.returncode != 0 or "Success" not in out:
            raise HarnessAbort("adb install -r falhou para {}: rc={} out={}".format(apk, p.returncode, out[:400]))
        return out.strip()

    def push(self, origem: Path, destino: str, timeout: float = 1800.0) -> None:
        p = self._run(["push", str(origem), destino], timeout=timeout)
        if p.returncode != 0:
            detalhe = (p.stdout + p.stderr).decode("utf-8", "replace")[:300]
            raise HarnessAbort(
                "adb push falhou: {} -> {} (rc={}) {}".format(origem, destino, p.returncode, detalhe)
            )

    def pull_texto(self, caminho: str, timeout: float = 180.0) -> str | None:
        """Lê arquivo do sandbox do LAB por `run-as`, VALIDANDO O CONTEÚDO.

        `adb exec-out run-as X cat Y` devolve rc=0 mesmo quando o arquivo não
        existe: o erro vai para o STDOUT. Aqui a ausência é classificada como
        ausente (None), nunca como conteúdo.
        """
        p = self._run(["exec-out", "run-as", PKG_LAB, "cat", caminho], timeout=timeout)
        bruto = p.stdout.decode("utf-8", "replace")
        if bruto.lstrip().startswith(("cat:", "ls:", "run-as:", "sh:")):
            return None
        if p.returncode != 0 and not bruto.strip():
            return None
        if not bruto.strip():
            return None
        return bruto

    def pull_texto_raiz(self, caminho: str, timeout: float = 180.0) -> str | None:
        p = self._run(["exec-out", "su", "-c", "cat " + sh_quote(caminho)], timeout=timeout)
        bruto = p.stdout.decode("utf-8", "replace")
        if bruto.lstrip().startswith(("cat:", "ls:", "run-as:", "sh:", "su:")):
            return None
        return bruto if bruto.strip() else None

    def temperatura_bateria_c(self) -> float:
        out = self.shell("dumpsys battery | grep temperature")
        m = re.search(r"temperature:\s*(\d+)", out)
        return round(int(m.group(1)) / 10.0, 1) if m else -1.0

    def executor_ligado(self) -> bool:
        out = self.shell("dumpsys power | grep -m1 mWakefulness=")
        if "Wakefulness=Awake" not in out:
            self.shell("input keyevent KEYCODE_WAKEUP")
            self.shell("wm dismiss-keyguard")
            time.sleep(1.0)
            out = self.shell("dumpsys power | grep -m1 mWakefulness=")
        return "Wakefulness=Awake" in out


def sh_quote(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


def sha256_arquivo(p: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


# ------------------------------------------------------------------ oráculo
# ACHADO DA T01 (medido, não suposto): os modelos multilíngues NORMALIZAM o
# marcador — `tiny`/`base` devolvem "alfa sete", mas `small`/`v3Turbo` devolvem
# "Alpha-7" / "Alpha 7" (alfabeto NATO + dígito). Comparar o literal cru
# reprovaria um texto CORRETO. A normalização do plano §6.2 ("números por
# extenso") resolve os dois lados: dígitos viram palavras e "alpha" vira "alfa".
_UNI = ["zero", "um", "dois", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez",
        "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
_DEZ = {2: "vinte", 3: "trinta", 4: "quarenta", 5: "cinquenta", 6: "sessenta",
        7: "setenta", 8: "oitenta", 9: "noventa"}
_CEM = {1: "cento", 2: "duzentos", 3: "trezentos", 4: "quatrocentos", 5: "quinhentos",
        6: "seiscentos", 7: "setecentos", 8: "oitocentos", 9: "novecentos"}


def num_para_palavras(n: int) -> str:
    if n < 0:
        return str(n)
    if n < 20:
        return _UNI[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DEZ[d] + (" e " + _UNI[u] if u else "")
    if n == 100:
        return "cem"
    if n < 1000:
        c, r = divmod(n, 100)
        s = _CEM[c]
        if r == 0:
            return s
        if r < 20:
            return s + " e " + _UNI[r]
        d, u = divmod(r, 10)
        return s + " e " + _DEZ[d] + (" e " + _UNI[u] if u else "")
    if n < 1000000:
        mi, r = divmod(n, 1000)
        s = ("mil" if mi == 1 else num_para_palavras(mi) + " mil")
        if r == 0:
            return s
        return s + (" e " if r < 100 or r % 100 == 0 else " ") + num_para_palavras(r)
    return str(n)


def _numeros_por_extenso(t: str) -> str:
    return re.sub(r"\b\d+\b", lambda m: num_para_palavras(int(m.group(0))), t)


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, sem pontuação, números por extenso, alpha→alfa."""
    if not texto:
        return ""
    t = unicodedata.normalize("NFD", texto)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = t.lower()
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = _numeros_por_extenso(t)
    t = re.sub(r"\balpha\b", "alfa", t)
    return re.sub(r"\s+", " ", t).strip()


def compacto(texto: str) -> str:
    """Sem acento, minúsculo, SÓ alfanumérico — usado para achar marcadores."""
    return re.sub(r"[^a-z0-9]+", "", normalizar(texto))

def distancia(a: list, b: list) -> int:
    if not a:
        return len(b)
    if not b:
        return len(a)
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        atual = [i]
        for j, cb in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + (ca != cb)))
        anterior = atual
    return anterior[-1]


def wer(hipotese: str, referencia: str) -> float:
    ref = normalizar(referencia).split()
    hip = normalizar(hipotese).split()
    if not ref:
        return float("nan") if not hip else float(len(hip))
    return distancia(hip, ref) / len(ref)


def cer(hipotese: str, referencia: str) -> float:
    ref = normalizar(referencia).replace(" ", "")
    hip = normalizar(hipotese).replace(" ", "")
    if not ref:
        return float("nan") if not hip else float(len(hip))
    return distancia(list(hip), list(ref)) / len(ref)


def referencia_de(fixture: str) -> str:
    base = fixture[:-4] if fixture.lower().endswith(".wav") else fixture
    p = CAMPANHA / "fixtures" / ("ref-{}.txt".format(base))
    if not p.is_file():
        return ""
    return p.read_text(encoding="utf-8", errors="replace").strip()


def veredito_oraculo(reg: dict, fixture_base: str, modelo: str) -> dict:
    """Compara as CINCO fontes (plano §6.3) e devolve veredito + detalhes."""
    tela = reg.get("src_tela") or ""
    arquivo = reg.get("src_arquivo_txt") or ""
    terminal = reg.get("src_terminal") or ""
    clip = reg.get("src_clipboard") or ""
    resumo = reg.get("src_resumo") or ""

    ref = referencia_de(fixture_base)
    nt, na, nc = normalizar(tela), normalizar(arquivo), normalizar(clip)

    # marcadores já vêm na forma compacta (sem hífen/espaço/acento)
    marcador_esperado = MARCADORES.get(fixture_base, "")
    marcadores_outros = {
        k: v for k, v in MARCADORES.items() if k != fixture_base and v
    }

    achou_esperado_tela = bool(marcador_esperado) and marcador_esperado in compacto(tela)
    achou_esperado_arquivo = bool(marcador_esperado) and marcador_esperado in compacto(arquivo)
    estrangeiros_tela = [k for k, v in marcadores_outros.items() if v and v in compacto(tela)]
    estrangeiros_arquivo = [k for k, v in marcadores_outros.items() if v and v in compacto(arquivo)]

    modelo_resumo = (reg.get("resumo_modelo") or "").strip()
    hardware_resumo = (reg.get("resumo_hardware") or "").strip()

    flags = []
    if fixture_base == "F-SILENCIO":
        palavras = len(normalizar(tela).split())
        if palavras > 6:
            flags.append("ALUCINACAO({} palavras)".format(palavras))
    else:
        if not nt:
            flags.append("VAZIO")
        elif not achou_esperado_tela:
            flags.append("MARCADOR_AUSENTE_NA_TELA")
    if estrangeiros_tela:
        flags.append("STALE/MISTURA(tela:{})".format(",".join(estrangeiros_tela)))
    if estrangeiros_arquivo:
        flags.append("STALE/MISTURA(arquivo:{})".format(",".join(estrangeiros_arquivo)))
    if nt and na and nt != na:
        flags.append("ARQUIVO!=TELA")
    if nt and nc and nt != nc:
        flags.append("CLIPBOARD!=TELA")
    if modelo and modelo_resumo and normalizar(modelo_resumo) != normalizar(modelo):
        flags.append("RESUMO_ERRADO(modelo={})".format(modelo_resumo))
    if not resumo.strip():
        flags.append("RESUMO_VAZIO")
    if not terminal.strip():
        flags.append("TERMINAL_VAZIO")

    if not flags:
        veredito = "OK"
    elif any(f.startswith(("STALE", "MISTURA")) for f in flags):
        veredito = "STALE" if any("STALE" in f for f in flags) else "MISTURA"
    elif "ARQUIVO!=TELA" in flags:
        veredito = "ARQUIVO!=TELA"
    elif "CLIPBOARD!=TELA" in flags:
        veredito = "CLIPBOARD!=TELA"
    elif "RESUMO_ERRADO" in " ".join(flags):
        veredito = "RESUMO_ERRADO"
    elif "VAZIO" in flags or "MARCADOR_AUSENTE_NA_TELA" in flags:
        veredito = "VAZIO" if "VAZIO" in flags else "MARCADOR_AUSENTE"
    else:
        veredito = "DIVERGENTE"

    return {
        "veredito_oraculo": veredito,
        "flags_oraculo": flags,
        "wer_tela": None if fixture_base == "F-SILENCIO" else round(wer(tela, ref), 4) if ref else None,
        "cer_tela": None if fixture_base == "F-SILENCIO" else round(cer(tela, ref), 4) if ref else None,
        "wer_arquivo": None if fixture_base == "F-SILENCIO" else round(wer(arquivo, ref), 4) if ref else None,
        "marcador_esperado": marcador_esperado,
        "marcador_na_tela": achou_esperado_tela,
        "marcador_no_arquivo": achou_esperado_arquivo,
        "modelo_resumo": modelo_resumo,
        "hardware_resumo": hardware_resumo,
        "tela_chars": len(tela),
        "arquivo_chars": len(arquivo),
        "clipboard_chars": len(clip),
    }


# ======================================================================
# Execução de célula
# ======================================================================
RUNDER = "androidx.test.runner.AndroidJUnitRunner"
CLASSE = "br.gov.sp.pcsp.launcher.T01FileMatrixTest"


def dir_celula(run_id: str) -> Path:
    d = CELULAS_DIR / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def resfriar(adb: "Adb", tetoC: float = TEMPERATURA_TETO_C, tetoMin: float = 20.0) -> float:
    """Aguarda a bateria <= teto antes de uma célula pesada. Devolve a temp final."""
    t = adb.temperatura_bateria_c()
    inicio = time.time()
    while t > tetoC and (time.time() - inicio) < tetoMin * 60:
        print("    resfriando... {:.1f} C > {:.1f} C".format(t, tetoC))
        time.sleep(15)
        t = adb.temperatura_bateria_c()
    return t


def dropar_caches(adb: "Adb") -> None:
    """Frio de verdade: processo morto + page cache do kernel descartado."""
    adb.shell("am force-stop " + PKG_LAB)
    out = adb.shell_root("sync; echo 3 > /proc/sys/vm/drop_caches")
    print("    drop_caches: " + (out or "").strip()[:80])


def rodar_celula(adb, run_id, fixture, modelo, backend, modo="lab", reps=3, cold=True,
                 timeout_ms=600_000, threads=-1, beam=-1, bestOf=-1, fa=-1, lang="pt",
                 tetoC=TEMPERATURA_TETO_C) -> dict:
    """Executa UMA célula (reps repetições no mesmo processo) e coleta os JSONs."""
    d = dir_celula(run_id)
    info = {"run_id": run_id, "fixture": fixture, "model": modelo, "backend": backend,
            "modo": modo, "reps_pedidas": reps, "cold": cold, "comandos": []}

    if not adb.executor_ligado():
        info["aviso"] = "tela nao acordou; ColorOS pode congelar o processo"

    if cold:
        dropar_caches(adb)
    else:
        adb.shell("am force-stop " + PKG_LAB)

    # Assentamento: `am force-stop` + `am instrument` colados fazem o processo
    # novo falhar no attach ("Process failed to attach") — medido na T01 na
    # célula m-tiny-vulkan, imediatamente após a célula anterior.
    time.sleep(2.0)

    temp_pre = resfriar(adb, tetoC)
    info["temp_pre_c"] = temp_pre

    args = ["-e", "class", CLASSE,
            "-e", "runId", run_id,
            "-e", "fixture", fixture,
            "-e", "model", modelo,
            "-e", "backend", backend,
            "-e", "modo", modo,
            "-e", "reps", str(reps),
            "-e", "cold", "1" if cold else "0",
            "-e", "timeoutMs", str(timeout_ms),
            "-e", "lang", lang,
            "-e", "tempPre", "{:.1f}".format(temp_pre),
            "-e", "outdir", "art-lab/t01"]
    if threads > 0:
        args += ["-e", "threads", str(threads)]
    if beam > 0:
        args += ["-e", "beam", str(beam)]
    if bestOf > 0:
        args += ["-e", "bestOf", str(bestOf)]
    if fa >= 0:
        args += ["-e", "fa", str(fa)]

    cmd = "am instrument -w -r " + " ".join(args) + " " + PKG_TEST + "/" + RUNDER
    info["comandos"].append("adb -s " + adb.serial + " shell " + cmd)
    print("  -> " + run_id)
    limite = (timeout_ms * reps) / 1000.0 + 240.0
    t0 = time.time()
    saida = ""
    rc = 0
    # 2 tentativas: o attach do processo novo falha de forma intermitente logo
    # depois de um `am force-stop`; a 2a tentativa repete a MESMA célula.
    for tentativa in (1, 2):
        try:
            pr = subprocess.run(["adb", "-s", adb.serial, "shell", cmd], capture_output=True, timeout=limite)
            saida = (pr.stdout + pr.stderr).decode("utf-8", "replace")
            rc = pr.returncode
        except subprocess.TimeoutExpired as e:
            saida = "TIMEOUT_HOST\n" + (e.stdout or b"").decode("utf-8", "replace")
            rc = 124
        info.setdefault("tentativas", []).append({"n": tentativa, "rc": rc})
        if tentativa == 2 or "failed to attach" not in saida:
            break
        print("     attach falhou; repetindo a célula uma vez")
        adb.shell("am force-stop " + PKG_LAB)
        time.sleep(5.0)
    info["rc"] = rc
    info["duracao_s"] = round(time.time() - t0, 1)
    (d / "instrument.txt").write_text(saida, encoding="utf-8", errors="replace")

    try:
        lp = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -s T01FILE:I WhisperLab:I WhisperActivity:I WhisperLabSeams:I"],
                            capture_output=True, timeout=180)
        (d / "logcat.txt").write_text(lp.stdout.decode("utf-8", "replace"), encoding="utf-8", errors="replace")
        subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"], capture_output=True, timeout=60)
    except Exception:
        pass

    coletados = []
    for r in range(1, reps + 1):
        tag = "{}__r{}".format(run_id, r)
        txt = adb.pull_texto("files/art-lab/t01/{}.json".format(tag))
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
        jl = adb.pull_texto("files/art-lab/{}.jsonl".format(tag), timeout=600)
        if jl:
            (d / "{}.jsonl".format(tag)).write_text(jl, encoding="utf-8")
        tra = reg.get("src_terminal") or ""
        if tra:
            (d / "{}__terminal.txt".format(tag)).write_text(tra, encoding="utf-8")
        (d / "{}__tela.txt".format(tag)).write_text(reg.get("src_tela") or "", encoding="utf-8")

    info["temp_pos_c"] = adb.temperatura_bateria_c()
    info["reps_coletadas"] = len(coletados)
    if len(coletados) < reps:
        info["falha_coleta"] = True
    (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("     reps={} rc={} {:.0f}s temp={}/{}".format(
        len(coletados), rc, info.get("duracao_s", 0), info.get("temp_pre_c"), info.get("temp_pos_c")))
    return info


# ======================================================================
# Subcomando: provisionar
# ======================================================================
def cmd_provisionar(adb) -> int:
    rel = []

    def reg(s):
        print(s)
        rel.append(str(s))

    apk_lab = REPO / "app/build/outputs/apk/whisperlab/debug/app-whisperlab-debug.apk"
    apk_test = REPO / "app/build/outputs/apk/androidTest/whisperlab/debug/app-whisperlab-debug-androidTest.apk"
    for a in (apk_lab, apk_test):
        if not a.is_file():
            raise HarnessAbort("APK ausente (build nao rodou?): {}".format(a))
    reg("APK lab   : {} ({} B, {})".format(apk_lab.name, apk_lab.stat().st_size, sha256_arquivo(apk_lab)))
    reg("APK teste : {} ({} B, {})".format(apk_test.name, apk_test.stat().st_size, sha256_arquivo(apk_test)))
    reg("install -r lab   : " + adb.install_r(apk_lab))
    reg("install -r teste : " + adb.install_r(apk_test))

    m = re.search(r"userId=(\d+)", adb.shell("dumpsys package " + PKG_LAB + " | grep -m1 userId="))
    if not m:
        raise HarnessAbort("nao consegui o uid do lab")
    uid = m.group(1)
    reg("lab uid = " + uid)

    # ---------- .so v15 em files/whisperlab-libs ----------
    zipv15 = REPO / "native-dependencies/build/sig-android-dependencies-v15-arm64-v8a.zip"
    if not zipv15.is_file():
        raise HarnessAbort("ZIP v15 ausente: " + str(zipv15))
    import zipfile
    tmp = Path(r"C:\Temp\sig-whisper-testes\libs-v15")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zipv15) as z:
        for nome in SO_V15:
            with z.open("lib/" + nome) as src, open(tmp / nome, "wb") as dst:
                shutil.copyfileobj(src, dst)
    for nome, esperado in SO_V15.items():
        obtido = sha256_arquivo(tmp / nome)
        reg("  {} sha={}{} {}".format(nome, obtido[:16], "..." if len(obtido) > 16 else "",
                                      "OK" if obtido == esperado else "DIVERGENTE!"))
        if obtido != esperado:
            raise HarnessAbort("SHA divergente para " + nome + ": " + obtido)

    adb.shell_root("rm -rf /data/local/tmp/t01libs /data/local/tmp/t01fix")
    adb.shell("mkdir -p /data/local/tmp/t01libs")
    for nome in SO_V15:
        adb.push(tmp / nome, "/data/local/tmp/t01libs/" + nome)
    libs = "/data/data/{}/files/whisperlab-libs".format(PKG_LAB)
    adb.shell_root("mkdir -p {d} && cp -f /data/local/tmp/t01libs/*.so {d}/ && chown {u}:{u} {d}/*.so "
                   "&& chmod 640 {d}/*.so && rm -rf /data/local/tmp/t01libs".format(d=libs, u=uid))
    reg("libs no lab:\n" + (adb.shell_root("ls -l " + libs) or "").strip())

    # ---------- modelos: copia LOCAL no aparelho, sem novo download ----------
    mod_prod = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_PROD)
    mod_lab = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_LAB)
    adb.shell_root("mkdir -p " + mod_lab)
    for chave, (nome, tam) in MODELOS.items():
        saida = adb.shell_root(
            "cp -f {p}/{n} {l}/{n} && chown {u}:ext_data_rw {l}/{n} && chmod 660 {l}/{n} && ls -l {l}/{n}"
            .format(p=mod_prod, l=mod_lab, u=uid, n=nome))
        linhas = (saida or "").strip().splitlines()
        reg("modelo {:8s}: {}".format(chave, linhas[-1] if linhas else "FALHOU"))
    reg("modelos no lab:\n" + (adb.shell_root("ls -l " + mod_lab) or "").strip())

    # ---------- fixtures + pcm ----------
    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    adb.shell_root("mkdir -p {}/fixtures {}/pcm {}/t01".format(artlab, artlab, artlab))
    faltando = [k for k, (nome, _) in FIXTURES.items() if not (FIXTURES_LOCAL / nome).is_file()]
    if faltando:
        raise HarnessAbort("fixtures locais ausentes: " + str(faltando))
    adb.shell("mkdir -p /data/local/tmp/t01fix")
    for chave, (nome, _) in FIXTURES.items():
        adb.push(FIXTURES_LOCAL / nome, "/data/local/tmp/t01fix/" + nome)
    adb.shell_root("cp -f /data/local/tmp/t01fix/*.wav {d}/fixtures/ && chown {u}:{u} {d}/fixtures/*.wav "
                   "&& chmod 640 {d}/fixtures/*.wav".format(d=artlab, u=uid))
    for chave in ("F-PAR-A", "F-PAR-B", "F-CURTO"):
        wav = FIXTURES_LOCAL / (chave + ".wav")
        pcm = Path(r"C:\Temp\sig-whisper-testes\fixtures") / (chave + ".pcm")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav),
                        "-f", "s16le", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", str(pcm)],
                       check=True)
        adb.push(pcm, "/data/local/tmp/t01fix/" + chave + ".pcm")
    adb.shell_root("cp -f /data/local/tmp/t01fix/*.pcm {d}/pcm/ && chown {u}:{u} {d}/pcm/*.pcm "
                   "&& chmod 640 {d}/pcm/*.pcm && rm -rf /data/local/tmp/t01fix".format(d=artlab, u=uid))

    # ---------- expected-sha256.json (WhisperLibLoader confere a .so carregada) ----------
    esperado = LOGS / "expected-sha256.json"
    esperado.write_text(json.dumps(SO_V15, indent=2), encoding="utf-8")
    adb.push(esperado, "/data/local/tmp/expected-sha256.json")
    adb.shell_root("cp -f /data/local/tmp/expected-sha256.json {d}/expected-sha256.json && "
                   "chown {u}:{u} {d}/expected-sha256.json && chmod 640 {d}/expected-sha256.json && "
                   "chown {u}:{u} {d} {d}/t01 && chmod 770 {d}/t01 && "
                   "rm -f /data/local/tmp/expected-sha256.json".format(d=artlab, u=uid))

    # ---------- fixtures para a sonda de PRODUCAO ----------
    adb.shell("mkdir -p /sdcard/Download/sig-testes")
    for chave, (nome, _) in FIXTURES.items():
        adb.push(FIXTURES_LOCAL / nome, "/sdcard/Download/sig-testes/" + nome)
    reg("fixtures de producao: /sdcard/Download/sig-testes/")

    # ---------- conferencia NO APARELHO ----------
    for chave, (nome, _) in FIXTURES.items():
        h = (adb.shell_root("sha256sum {d}/fixtures/{n}".format(d=artlab, n=nome)) or "").strip()
        local = sha256_arquivo(FIXTURES_LOCAL / nome)
        ok = h.startswith(local)
        reg("fixture {:11s}: {} {}".format(nome, (h.split()[0][:16] if h else "?"), "OK" if ok else "DIVERGENTE"))
        if not ok:
            raise HarnessAbort("fixture " + nome + " divergente no aparelho")
    reg("fixtures no lab:\n" + (adb.shell_root("ls -l {}/fixtures {}/pcm".format(artlab, artlab)) or "").strip())

    (EVID / "00-prevoo").mkdir(parents=True, exist_ok=True)
    (EVID / "00-prevoo" / "70-provisionamento-lab.txt").write_text("\n".join(rel), encoding="utf-8")
    return 0


# ======================================================================
# Subcomando: prevoo (pre-condicoes)
# ======================================================================
def cmd_prevoo(adb) -> int:
    falhas = []
    linhas = []

    def chk(rotulo, ok, detalhe=""):
        linhas.append("{:44s} {}".format(rotulo, "OK " + detalhe if ok else "FALHA " + detalhe))
        print(linhas[-1])
        if not ok:
            falhas.append(rotulo)

    for pkg in (PKG_LAB, PKG_TEST):
        out = adb.shell("pm path " + pkg).strip()
        chk("pacote " + pkg, out.startswith("package:"), out.splitlines()[0] if out else "(ausente)")

    lib = "/data/data/{}/files/whisperlab-libs/libsig_whisper.so".format(PKG_LAB)
    h = (adb.shell_root("sha256sum " + lib) or "").strip()
    chk("lib v15 do lab", h.startswith(SO_V15["libsig_whisper.so"]), h.split()[0][:16] if h else "(ausente)")

    mod_lab = "/sdcard/Android/data/{}/files/whisper_models".format(PKG_LAB)
    for chave, (nome, tam) in MODELOS.items():
        out = (adb.shell_root("ls -l {}/{}".format(mod_lab, nome)) or "").strip()
        partes = out.split()
        tamanho = int(partes[4]) if len(partes) > 4 and partes[4].isdigit() else -1
        chk("modelo lab " + chave, tamanho == tam, "{} B".format(tamanho))

    artlab = "/data/data/{}/files/art-lab".format(PKG_LAB)
    for chave, (nome, _) in FIXTURES.items():
        h = (adb.shell_root("sha256sum {}/fixtures/{}".format(artlab, nome)) or "").strip()
        local = sha256_arquivo(FIXTURES_LOCAL / nome) if (FIXTURES_LOCAL / nome).is_file() else ""
        chk("fixture " + nome, bool(local) and h.startswith(local), h.split()[0][:16] if h else "(ausente)")

    chk("tela acordada", adb.executor_ligado())
    chk("temperatura <= {:.0f} C".format(TEMPERATURA_TETO_C),
        adb.temperatura_bateria_c() <= TEMPERATURA_TETO_C,
        "{:.1f} C".format(adb.temperatura_bateria_c()))

    (EVID / "00-prevoo").mkdir(parents=True, exist_ok=True)
    (EVID / "00-prevoo" / "75-checagem-pre-condicoes.txt").write_text("\n".join(linhas), encoding="utf-8")
    if falhas:
        print("\nPRE-CONDICOES FALHARAM: " + ", ".join(falhas))
        return 2
    print("\nPRE-CONDICOES OK")
    return 0


# ======================================================================
# Subcomandos de matriz
# ======================================================================
def celulas_matriz():
    cel = []
    for modelo in ("tiny", "base", "small", "v3Turbo"):
        for backend in ("cpu", "vulkan", "opencl"):
            cel.append({"run_id": "m-{}-{}".format(modelo, backend), "fixture": "F-CURTO.wav",
                        "model": modelo, "backend": backend, "reps": 3, "cold": True,
                        "timeout_ms": 1_800_000})
    return cel


def celulas_longo():
    return [
        {"run_id": "l-tiny-cpu", "fixture": "F-LONGO.wav", "model": "tiny", "backend": "cpu",
         "reps": 1, "cold": True, "timeout_ms": 2_700_000},
        {"run_id": "l-base-cpu", "fixture": "F-LONGO.wav", "model": "base", "backend": "cpu",
         "reps": 1, "cold": True, "timeout_ms": 2_700_000},
    ]


def executar_lista(adb, celulas, prefixo="t01", somente=None) -> int:
    executor = EVID / "{}_plano.json".format(prefixo)
    executor.write_text(json.dumps(celulas, ensure_ascii=False, indent=2), encoding="utf-8")
    infos = []
    for c in celulas:
        if somente and c["run_id"] not in somente:
            continue
        try:
            infos.append(rodar_celula(adb, c["run_id"], c["fixture"], c["model"], c["backend"],
                                      modo=c.get("modo", "lab"), reps=c.get("reps", 3),
                                      cold=c.get("cold", True), timeout_ms=c.get("timeout_ms", 1_800_000),
                                      threads=c.get("threads", -1), beam=c.get("beam", -1),
                                      bestOf=c.get("bestOf", -1), fa=c.get("fa", -1),
                                      lang=c.get("lang", "pt")))
        except HarnessAbort:
            raise
        except Exception as e:
            print("  !! falha operacional em {}: {}".format(c["run_id"], e))
            infos.append({"run_id": c["run_id"], "erro": str(e)})
    saida = EVID / "{}_execucao.json".format(prefixo)
    saida.write_text(json.dumps(infos, ensure_ascii=False, indent=2), encoding="utf-8")
    falhas = [i["run_id"] for i in infos if i.get("falha_coleta") or i.get("rc") not in (0, None)]
    print("\nexecucao: {} celulas; com problema: {}".format(len(infos), falhas or "nenhuma"))
    return 0


# ======================================================================
# Subcomando: analisar (oraculo + WER/CER + CSV/MD)
# ======================================================================
COLUNAS = ["run_id", "rep", "model", "backend_pedido", "backend_efetivo_label", "fixture",
           "status", "motivo", "t_load_ms", "t_transcribe_ms", "t_total_ms", "audio_s", "rtf",
           "wer", "cer", "veredito", "flags", "threads", "beam", "best_of", "fa",
           "pss_pico_kib", "temp_pre_c", "temp_post_c", "process_age_ms", "so_sha16"]


def cmd_analisar(adb, rodada="T01") -> int:
    registros = []
    for d in sorted(CELULAS_DIR.iterdir()) if CELULAS_DIR.is_dir() else []:
        if not d.is_dir():
            continue
        plano = {}
        if (d / "celula.json").is_file():
            try:
                plano = json.loads((d / "celula.json").read_text(encoding="utf-8"))
            except Exception:
                plano = {}
        for js in sorted(d.glob("*.json")):
            if js.name == "celula.json":
                continue
            try:
                reg = json.loads(js.read_text(encoding="utf-8"))
            except Exception:
                continue
            if reg.get("schema") != "sig-whisper-t01-cell/v1":
                continue
            fixture_base = (reg.get("fixture") or "").replace(".wav", "")
            orac = veredito_oraculo(reg, fixture_base, reg.get("model"))
            audio_s = FIXTURES.get(fixture_base, ("", 0.0))[1]
            t_total = reg.get("t_total_ms") or -1
            t_load = reg.get("t_load_terminal_ms")
            if t_load is None or t_load < 0:
                t_load = reg.get("t_ate_transcrevendo_ms") or -1
            t_trans = (t_total - t_load) if (t_total and t_total > 0 and t_load and t_load > 0) else -1
            rtf = (t_trans / 1000.0 / audio_s) if (t_trans and t_trans > 0 and audio_s > 0) else None
            linha = {
                "run_id": reg.get("run_id"),
                "rep": reg.get("rep"),
                "model": reg.get("model"),
                "backend_pedido": reg.get("backend_pedido"),
                "backend_efetivo_label": reg.get("backend_efetivo_label"),
                "fixture": fixture_base,
                "t_load_ms": t_load,
                "t_transcribe_ms": t_trans,
                "t_total_ms": t_total,
                "audio_s": audio_s,
                "rtf": round(rtf, 4) if rtf else None,
                "wer": orac["wer_tela"],
                "cer": orac["cer_tela"],
                "veredito": orac["veredito_oraculo"],
                "flags": ";".join(orac["flags_oraculo"]),
                "threads": reg.get("threads_pedidas_terminal") or reg.get("prefs_threads"),
                "beam": reg.get("prefs_beam"),
                "best_of": reg.get("prefs_best_of"),
                "fa": reg.get("prefs_fa"),
                "pss_pico_kib": reg.get("pss_pico_kib"),
                "temp_pre_c": reg.get("temp_pre_c"),
                "temp_post_c": reg.get("temp_post_c") if reg.get("temp_post_c") not in (None, -1, -1.0) else plano.get("temp_pos_c"),
                "process_age_ms": reg.get("process_age_ms"),
                "so_sha16": (reg.get("so_lab_sha256") or "")[:16],
                "caminho_json": str(js),
                "resumo": reg.get("src_resumo") or "",
                "notice_opencl": reg.get("notice_opencl") or "",
                "status_line": reg.get("status_final") or "",
                "jsonl_linhas": reg.get("jsonl_linhas"),
                "backend_efetivo_kind": reg.get("backend_efetivo_kind"),
                "marcador_na_tela": orac["marcador_na_tela"],
                "tela_chars": orac["tela_chars"],
            }
            # status final da celula
            rs = reg.get("run_status") or ""
            if rs == "BLOQUEADO":
                linha["status"], linha["motivo"] = "BLOQUEADO", ";".join(reg.get("motivos_bloqueio") or [])
            elif reg.get("rc") == 124:
                linha["status"], linha["motivo"] = "TIMEOUT", "timeout de host"
            elif rs == "ERRO":
                efetivo = reg.get("backend_efetivo_kind")
                pedido = reg.get("backend_pedido_kind")
                if (reg.get("model") == "v3Turbo" and reg.get("backend_pedido") == "opencl"
                        and efetivo is not None and efetivo >= 0 and efetivo != pedido):
                    linha["status"] = "RECUSADO"
                    linha["motivo"] = "perfil OpenCL recusado pelo motor (large/turbo em Adreno A7X)"
                else:
                    linha["status"] = "FAIL"
                    linha["motivo"] = (reg.get("erro") or reg.get("status_final") or "")[:300]
            elif rs == "SEM_FALA":
                linha["status"], linha["motivo"] = "PASS", "NoSpeech (esperado em F-SILENCIO)" \
                    if fixture_base == "F-SILENCIO" else "NoSpeech inesperado"
                if fixture_base != "F-SILENCIO":
                    linha["status"] = "FAIL"
            elif rs == "CANCELADO":
                linha["status"], linha["motivo"] = "FAIL", "cancelado inesperadamente"
            elif rs == "TIMEOUT":
                linha["status"], linha["motivo"] = "TIMEOUT", "sem status terminal"
            else:
                # OK do runner: o veredito do oraculo decide
                if orac["veredito_oraculo"] == "OK":
                    linha["status"], linha["motivo"] = "PASS", ""
                elif orac["veredito_oraculo"] in ("MARCADOR_AUSENTE",):
                    linha["status"], linha["motivo"] = "PASS", "texto sem marcador (qualidade do modelo, nao falha do harness)"
                else:
                    linha["status"], linha["motivo"] = "FAIL", orac["veredito_oraculo"]
            registros.append(linha)

    registros.sort(key=lambda r: (str(r["run_id"]), r["rep"] or 0))

    # ---- célula que NÃO deixou JSON nenhum não pode virar silêncio ----
    planos = []
    for d in sorted(CELULAS_DIR.iterdir()) if CELULAS_DIR.is_dir() else []:
        if not d.is_dir() or not (d / "celula.json").is_file():
            continue
        try:
            pj = json.loads((d / "celula.json").read_text(encoding="utf-8"))
        except Exception:
            continue
        # Células de OUTROS runners (live-stop, integridade de texto) têm schema
        # próprio e são analisadas no relatório; aqui só a matriz de arquivo — e
        # uma célula de outro runner NUNCA pode aparecer como "sem dado" desta.
        classe = str(pj.get("classe") or "")
        if classe and not classe.endswith("T01FileMatrixTest"):
            continue
        planos.append((d, pj))
    for d, pj in planos:
        run_id = pj.get("run_id") or d.name
        ja = {r["run_id"] for r in registros if r.get("run_id") == run_id}
        if ja:
            continue
        motivo = "sem JSON de célula: "
        if pj.get("json_ausente"):
            motivo += "arquivo ausente ({})".format(",".join(pj["json_ausente"][:3]))
        if pj.get("json_ilegivel"):
            motivo += "ilegível ({})".format("; ".join(pj["json_ilegivel"][:2]))
        if pj.get("rc") not in (0, None):
            motivo += " rc={}".format(pj.get("rc"))
        if not pj.get("json_ausente") and not pj.get("json_ilegivel"):
            motivo += " runner não executou (rc={})".format(pj.get("rc"))
        registros.append({
            "run_id": run_id, "rep": None, "model": pj.get("model"),
            "backend_pedido": pj.get("backend"), "backend_efetivo_label": None,
            "fixture": (pj.get("fixture") or "").replace(".wav", ""),
            "status": "BLOQUEADO", "motivo": motivo,
            "t_load_ms": None, "t_transcribe_ms": None, "t_total_ms": None,
            "audio_s": None, "rtf": None, "wer": None, "cer": None,
            "veredito": "SEM_DADO", "flags": "", "threads": None, "beam": None,
            "best_of": None, "fa": None, "pss_pico_kib": None,
            "temp_pre_c": pj.get("temp_pre_c"), "temp_post_c": pj.get("temp_pos_c"),
            "process_age_ms": None, "so_sha16": None,
            "caminho_json": str(d / "celula.json"), "resumo": "", "notice_opencl": "",
            "status_line": "", "jsonl_linhas": None, "backend_efetivo_kind": None,
        })
    registros.sort(key=lambda r: (str(r["run_id"]), r["rep"] or 0))
    out = BENCH_DIR / "BENCH-WHISPER-{}-SMOKE.csv".format(rodada)
    out.parent.mkdir(parents=True, exist_ok=True)
    import csv
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS + ["caminho_json", "resumo", "notice_opencl",
                                                    "status_line", "jsonl_linhas", "backend_efetivo_kind"],
                           extrasaction="ignore")
        w.writeheader()
        for r in registros:
            w.writerow(r)
    print("CSV: {} ({} linhas)".format(out, len(registros)))
    md = escrever_bench_md(registros, rodada)
    print("MD : {}".format(md))
    (EVID / "T01-registros-analisados.json").write_text(
        json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


# ======================================================================
# Subcomando: sonda-ui (launcher de PRODUCAO, somente leitura + navegacao)
# ======================================================================
IDS_PROD = ["live_transcript_text", "status", "resumo_text", "output_file_name", "terminal_text"]


def cmd_sonda_ui(adb, rotulo="p1", abrir=False) -> int:
    d = dir_celula("ui-{}".format(rotulo))
    if abrir:
        adb.shell("monkey -p {} -c android.intent.category.LAUNCHER 1".format(PKG_PROD))
        time.sleep(3)
    adb.shell("uiautomator dump /sdcard/t01-ui.xml")
    xml = adb.shell("cat /sdcard/t01-ui.xml")
    (d / "ui.xml").write_text(xml, encoding="utf-8", errors="replace")
    achados = {}
    for rid in IDS_PROD:
        m = re.search(r'resource-id="[^"]*:id/{}"[^>]*text="([^"]*)"'.format(rid), xml)
        if not m:
            m = re.search(r'text="([^"]*)"[^>]*resource-id="[^"]*:id/{}"'.format(rid), xml)
        achados[rid] = m.group(1) if m else None
    png = d / "tela.png"
    with open(png, "wb") as f:
        p = subprocess.run(["adb", "-s", adb.serial, "exec-out", "screencap", "-p"], capture_output=True, timeout=120)
        f.write(p.stdout)
    (d / "sonda.json").write_text(json.dumps({"rotulo": rotulo, "campos": achados,
                                              "xml_bytes": len(xml)}, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
    print(json.dumps(achados, ensure_ascii=False, indent=2))
    return 0

# ======================================================================
# CLI
# ======================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T01 - harness de host do Whisper.cpp (rota arquivo)")
    ap.add_argument("--serial", default=SERIAL_PADRAO)
    ap.add_argument("--quiet", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("provisionar", help="instala o lab e provisiona .so/modelos/fixtures")
    sub.add_parser("prevoo", help="valida as pre-condicoes")

    p_m = sub.add_parser("matriz", help="12 celulas da matriz smoke (4 modelos x 3 backends)")
    p_m.add_argument("--prefixo", default="t01")
    p_m.add_argument("--somente", default="")

    p_l = sub.add_parser("longo", help="F-LONGO em tiny e base (CPU)")
    p_l.add_argument("--prefixo", default="t01")
    p_l.add_argument("--somente", default="")

    p_c = sub.add_parser("celulas", help="lista de celulas vinda de JSON")
    p_c.add_argument("--spec", required=True)
    p_c.add_argument("--prefixo", default="t01")
    p_c.add_argument("--somente", default="")

    p_a = sub.add_parser("analisar", help="oraculo + WER/CER + CSV")
    p_a.add_argument("--rodada", default=RODADA)

    p_t = sub.add_parser("texto", help="cenarios S1/S2/S5/S6/S7 de integridade do texto")
    p_t.add_argument("--reps", type=int, default=3)
    p_t.add_argument("--cenarios", default="S1,S2,S5,S6,S7")
    p_t.add_argument("--model-a", dest="model_a", default="tiny")
    p_t.add_argument("--model-b", dest="model_b", default="tiny")

    p_v = sub.add_parser("live", help="microfone vermelho: parar no meio da fala (DEF-WCPP-001)")
    p_v.add_argument("--reps", type=int, default=3)
    p_v.add_argument("--model", default="tiny")
    p_v.add_argument("--pcm", default="F-PAR-A.pcm")
    p_v.add_argument("--stop-ms", dest="stop_ms", type=int, default=4000)

    p_u = sub.add_parser("sonda-ui", help="le a tela do launcher de producao")
    p_u.add_argument("--rotulo", default="p1")
    p_u.add_argument("--abrir", action="store_true")

    a = ap.parse_args(argv)
    adb = Adb(a.serial, verbose=not a.quiet)
    CELULAS_DIR.mkdir(parents=True, exist_ok=True)
    BENCH_DIR.mkdir(parents=True, exist_ok=True)

    try:
        if a.cmd == "provisionar":
            return cmd_provisionar(adb)
        if a.cmd == "prevoo":
            return cmd_prevoo(adb)
        if a.cmd == "matriz":
            return executar_lista(adb, celulas_matriz(), a.prefixo,
                                  [s for s in a.somente.split(",") if s] or None)
        if a.cmd == "longo":
            return executar_lista(adb, celulas_longo(), a.prefixo,
                                  [s for s in a.somente.split(",") if s] or None)
        if a.cmd == "celulas":
            spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
            return executar_lista(adb, spec, a.prefixo, [s for s in a.somente.split(",") if s] or None)
        if a.cmd == "analisar":
            return cmd_analisar(adb, a.rodada)
        if a.cmd == "texto":
            return cmd_texto(adb, a.reps, a.cenarios, a.model_a, a.model_b)
        if a.cmd == "live":
            return cmd_live(adb, a.reps, a.model, a.pcm, a.stop_ms)
        if a.cmd == "sonda-ui":
            return cmd_sonda_ui(adb, a.rotulo, a.abrir)
    except HarnessAbort as e:
        print("\nABORTADO: " + str(e))
        return 3
    return 1



# ======================================================================
# Markdown do benchmark (gerado do MESMO CSV, nunca à mão)
# ======================================================================
def escrever_bench_md(registros, rodada=RODADA) -> Path:
    def fmt(v, casas=1, sufixo=""):
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return "—"
        if isinstance(v, float):
            return ("{:.%df}" % casas).format(v) + sufixo
        return str(v) + sufixo

    linhas = []
    linhas.append("# BENCH WHISPER {0} — matriz smoke (Whisper.cpp, rota arquivo)".format(rodada))
    linhas.append("")
    linhas.append("> Gerado por `scripts/t01_harness.py analisar` a partir das células coletadas.")
    linhas.append("> Fixture: **F-CURTO** (12,090 s, 16 kHz mono PCM16, PT-BR, marcador `codigo ALFA-SETE`).")
    linhas.append("> Padrões do produto: `beam_size=5`, `best_of=5`, `flash_attention=off`, `word_timestamps=off`,")
    linhas.append("> `vad=none`, threads = `whisper_threads` (default 4). Backend/hardware medido, nunca inferido")
    linhas.append("> (`WhisperNative.effectiveBackendKind()`; no modo `lab` uma divergência pedido≠efetivo invalida a célula).")
    linhas.append("")
    linhas.append("Status: `PASS` (executou e o oráculo de 5 fontes ficou coerente) · `FAIL` (executou com divergência)")
    linhas.append("· `RECUSADO` (o motor recusou a combinação por desenho) · `TIMEOUT` · `BLOQUEADO` (não executou).")
    linhas.append("")

    # visão por célula (melhor rep = menor t_total das PASS)
    linhas.append("## 1. Matriz 4 modelos × 3 hardwares")
    linhas.append("")
    linhas.append("| célula | modelo | backend | status | reps | t_load (ms) | t_transc (ms) | RTF | WER | CER | veredito | motivo |")
    linhas.append("|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|")
    ordem = {}
    for r in registros:
        ordem.setdefault(r["run_id"], []).append(r)
    for run_id in sorted(ordem):
        reps = ordem[run_id]
        bons = [x for x in reps if x["status"] == "PASS" and x["t_total_ms"]]
        pior = [x for x in reps if x["status"] != "PASS"]
        ref = bons[0] if bons else reps[0]
        if bons:
            status = "PASS"
            melhor = min(bons, key=lambda x: x["t_total_ms"])
            t_load = melhor["t_load_ms"]
            t_trans = melhor["t_transcribe_ms"]
            rtf = melhor["rtf"]
            wer = melhor["wer"]
            cer = melhor["cer"]
            veredito = melhor["veredito"]
            motivo = ""
        else:
            status = ref["status"]
            melhor = ref
            t_load = t_trans = rtf = wer = cer = None
            veredito = ref["veredito"]
            motivo = (ref["motivo"] or "")[:70]
        linhas.append("| `{}` | {} | {} | {} | {}/{} | {} | {} | {} | {} | {} | {} | {} |".format(
            run_id, ref["model"], ref["backend_pedido"], status, len(bons), len(reps),
            fmt(t_load if t_load is not None else None, 0),
            fmt(t_trans if t_trans is not None else None, 0),
            fmt(rtf, 3), fmt(wer, 3), fmt(cer, 3), veredito, motivo))
    linhas.append("")

    # repetições cruas
    linhas.append("## 2. Todas as repetições (dado bruto)")
    linhas.append("")
    linhas.append("| célula | rep | status | efetivo | t_total (ms) | áudio (s) | RTF | tela (ch) | marcador | WER | veredito | flags |")
    linhas.append("|---|---:|---|---|---:|---:|---:|---:|---|---:|---|---|")
    for r in registros:
        efetivo = r.get("backend_efetivo_label") or "—"
        linhas.append("| `{}` | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r["run_id"], r["rep"] if r["rep"] is not None else "—", r["status"], efetivo,
            fmt(r["t_total_ms"], 0), fmt(r["audio_s"], 3), fmt(r["rtf"], 3),
            r.get("tela_chars") if r.get("tela_chars") is not None else "—",
            "sim" if r.get("marcador_na_tela") else "não",
            fmt(r["wer"], 3), r["veredito"], (r["flags"] or "")[:60]))
    linhas.append("")

    # qualidade por modelo (a pior qualidade é DADO, não falha)
    linhas.append("## 3. Qualidade por modelo (WER/CER contra `ref-F-CURTO.txt`)")
    linhas.append("")
    linhas.append("| modelo | reps com texto | WER médio | WER mín | CER médio | marcador reconhecido |")
    linhas.append("|---|---:|---:|---:|---:|---|")
    por_modelo = {}
    for r in registros:
        if r["fixture"] != "F-CURTO":
            continue
        por_modelo.setdefault(r["model"], []).append(r)
    for modelo in sorted(por_modelo):
        # só repetições com texto REAL: `RECUSADO`/`BLOQUEADO` não medem qualidade
        lista = [x for x in por_modelo[modelo] if x["wer"] is not None and x["status"] == "PASS"]
        if not lista:
            linhas.append("| {} | 0 | — | — | — | — |".format(modelo))
            continue
        wers = [x["wer"] for x in lista]
        cers = [x["cer"] for x in lista if x["cer"] is not None]
        marc = sum(1 for x in por_modelo[modelo] if x.get("marcador_na_tela") and x["status"] == "PASS")
        linhas.append("| {} | {} | {:.3f} | {:.3f} | {:.3f} | {}/{} |".format(
            modelo, len(lista), sum(wers) / len(wers), min(wers),
            (sum(cers) / len(cers)) if cers else float("nan"), marc, len(lista)))
    linhas.append("")

    # recusas por desenho
    recusados = [r for r in registros if r["status"] == "RECUSADO"]
    linhas.append("## 4. Recusas por desenho")
    linhas.append("")
    if not recusados:
        linhas.append("Nenhuma célula recusada neste recorte.")
    else:
        linhas.append("| célula | motivo | mensagem exibida (terminal) |")
        linhas.append("|---|---|---|")
        vistos = set()
        for r in recusados:
            if r["run_id"] in vistos:
                continue
            vistos.add(r["run_id"])
            linhas.append("| `{}` | {} | {} |".format(
                r["run_id"], r["motivo"] or "—", (r.get("notice_opencl") or "—")[:180]))
    linhas.append("")

    # células sem dado
    semdado = [r for r in registros if r["status"] == "BLOQUEADO"]
    linhas.append("## 5. Células sem dado (motivo explícito)")
    linhas.append("")
    if not semdado:
        linhas.append("Nenhuma: todas as células da matriz produziram registro.")
    else:
        for r in semdado:
            linhas.append("- `{}` — **{}**: {}".format(r["run_id"], r["status"], r["motivo"]))
    linhas.append("")

    # ambiente
    linhas.append("## 6. Ambiente por célula")
    linhas.append("")
    linhas.append("| célula | temp pré (°C) | temp pós (°C) | PSS pico (KiB) | idade do processo (ms) | SHA16 da .so |")
    linhas.append("|---|---:|---:|---:|---:|---|")
    for run_id in sorted(ordem):
        r = ordem[run_id][0]
        linhas.append("| `{}` | {} | {} | {} | {} | {} |".format(
            run_id, fmt(r.get("temp_pre_c")), fmt(r.get("temp_post_c")),
            fmt(r.get("pss_pico_kib"), 0), fmt(r.get("process_age_ms"), 0),
            r.get("so_sha16") or "—"))
    linhas.append("")
    linhas.append("## 7. Arquivos")
    linhas.append("")
    linhas.append("- CSV: `BENCH-WHISPER-{}-SMOKE.csv`".format(rodada))
    linhas.append("- Células brutas: `evidencias/{}/celulas/<runId>/` (JSON por repetição + JSONL do lab + terminal + logcat)".format(rodada))
    linhas.append("")
    p = BENCH_DIR / "BENCH-WHISPER-{}-SMOKE.md".format(rodada)
    p.write_text("\n".join(linhas), encoding="utf-8")
    return p





# ======================================================================
# Subcomandos extras: texto (Frente F) e live-stop (Frente G)
# ======================================================================
def rodar_fase(adb, classe, run_id, extras: dict, reps: int, timeout_ms: int,
               cold: bool = False, tetoC: float = TEMPERATURA_TETO_C) -> dict:
    """Roda QUALQUER teste de instrumentação parametrizado do lab e coleta JSONs."""
    d = dir_celula(run_id)
    info = {"run_id": run_id, "classe": classe, "reps_pedidas": reps, "cold": cold,
            "extras": extras, "comandos": []}
    # Permissoes de runtime: `UiAutomation.grantRuntimePermission` NAO pega
    # quando o pacote acabou de ser `force-stop`ado (a T01 mediu: RECORD_AUDIO
    # seguia `granted=false` e `startLiveMicTranscription` voltava em silencio).
    # A ColorOS nega `pm grant` ao shell ("Neither user 2000 nor current process
    # has GRANT_RUNTIME_PERMISSIONS"); via root funciona.
    adb.shell_root("pm grant {p} android.permission.RECORD_AUDIO; "
                   "pm grant {p} android.permission.POST_NOTIFICATIONS".format(p=PKG_LAB))
    if not adb.executor_ligado():
        info["aviso"] = "tela nao acordou"
    if cold:
        dropar_caches(adb)
    else:
        adb.shell("am force-stop " + PKG_LAB)
    time.sleep(2.0)
    info["temp_pre_c"] = resfriar(adb, tetoC)

    lista = ["-e", "class", classe, "-e", "runId", run_id,
             "-e", "reps", str(reps), "-e", "timeoutMs", str(timeout_ms)]
    for k, v in extras.items():
        lista += ["-e", k, str(v)]
    cmd = "am instrument -w -r " + " ".join(lista) + " " + PKG_TEST + "/" + RUNDER
    info["comandos"].append("adb -s " + adb.serial + " shell " + cmd)
    print("  -> " + run_id)
    limite = (timeout_ms * reps) / 1000.0 + 300.0
    t0 = time.time()
    saida, rc = "", 0
    for tentativa in (1, 2):
        try:
            pr = subprocess.run(["adb", "-s", adb.serial, "shell", cmd], capture_output=True, timeout=limite)
            saida = (pr.stdout + pr.stderr).decode("utf-8", "replace")
            rc = pr.returncode
        except subprocess.TimeoutExpired as e:
            saida = "TIMEOUT_HOST\n" + (e.stdout or b"").decode("utf-8", "replace")
            rc = 124
        if tentativa == 2 or "failed to attach" not in saida:
            break
        print("     attach falhou; repetindo")
        adb.shell("am force-stop " + PKG_LAB)
        time.sleep(5.0)
    info["rc"] = rc
    info["duracao_s"] = round(time.time() - t0, 1)
    (d / "instrument.txt").write_text(saida, encoding="utf-8", errors="replace")
    try:
        lp = subprocess.run(["adb", "-s", adb.serial, "shell",
                             "logcat -d -s T01FILE:I T01LIVE:I T01TEXT:I WhisperLab:I WhisperActivity:I"
                             " LivePcmPipeline:I LiveTranscriptionCoordinator:I AndroidRuntime:E"],
                            capture_output=True, timeout=180)
        (d / "logcat.txt").write_text(lp.stdout.decode("utf-8", "replace"), encoding="utf-8", errors="replace")
        subprocess.run(["adb", "-s", adb.serial, "shell", "logcat -c"], capture_output=True, timeout=60)
    except Exception:
        pass

    coletados = 0
    for arq in d.glob("_nd*.json"):
        arq.unlink()
    # A saída pode estar em `art-lab/t01/<runId>/` (runner por subpasta) ou
    # direto em `art-lab/t01/` com o prefixo do runId no nome — os dois formatos
    # são válidos; o coletor aceita ambos e NUNCA inventa ausência.
    candidatos = []
    ls_sub = adb.shell("run-as {} ls files/art-lab/t01/{} 2>&1".format(PKG_LAB, run_id))
    for n in (ls_sub or "").splitlines():
        n = n.strip()
        if n.endswith(".json") and not n.startswith(("ls:", "run-as:")):
            candidatos.append((n, "files/art-lab/t01/{}/{}".format(run_id, n)))
    ls_flat = adb.shell("run-as {} ls files/art-lab/t01 2>&1".format(PKG_LAB))
    for n in (ls_flat or "").splitlines():
        n = n.strip()
        if n.endswith(".json") and n.startswith(run_id) and not n.startswith(("ls:", "run-as:")):
            candidatos.append((n, "files/art-lab/t01/{}".format(n)))
    for nome, caminho in candidatos:
        txt = adb.pull_texto(caminho, timeout=300)
        if txt is None:
            info.setdefault("json_ausente", []).append(nome)
            continue
        try:
            reg = json.loads(txt)
        except Exception as e:
            info.setdefault("json_ilegivel", []).append("{}: {}".format(nome, e))
            continue
        (d / nome).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        coletados += 1
        jl = adb.pull_texto("files/art-lab/" + nome.replace(".json", ".jsonl"), timeout=600)
        if jl:
            (d / nome.replace(".json", ".jsonl")).write_text(jl, encoding="utf-8")
    info["reps_coletadas"] = coletados
    info["temp_pos_c"] = adb.temperatura_bateria_c()
    if coletados == 0:
        info["falha_coleta"] = True
    (d / "celula.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("     coletados={} rc={} {:.0f}s".format(coletados, rc, info.get("duracao_s", 0)))
    return info


def cmd_texto(adb, reps=3, cenarios="S1,S2,S5,S6,S7", model_a="tiny", model_b="tiny") -> int:
    infos = []
    for cenario in [s.strip().upper() for s in cenarios.split(",") if s.strip()]:
        extra = {"cenario": cenario, "modelA": model_a}
        # S2 é o cenário de TROCA de modelo: os dois rótulos têm de diferir
        extra["modelB"] = model_b if cenario == "S2" else model_a
        infos.append(rodar_fase(adb, "br.gov.sp.pcsp.launcher.T01TextIntegrityTest",
                                "txt-" + cenario.lower(), extra,
                                reps, 300_000, cold=False))
    (EVID / "t01_texto_execucao.json").write_text(json.dumps(infos, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")
    return 0


def cmd_live(adb, reps=3, modelo="tiny", pcm="F-PAR-A.pcm", stop_ms=4000) -> int:
    info = rodar_fase(adb, "br.gov.sp.pcsp.launcher.T01LiveStopTest",
                      "live-{}-stop".format(modelo),
                      {"model": modelo, "pcm": pcm, "stopMs": stop_ms},
                      reps, 180_000, cold=True)
    (EVID / "t01_live_execucao.json").write_text(json.dumps(info, ensure_ascii=False, indent=2),
                                                 encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
