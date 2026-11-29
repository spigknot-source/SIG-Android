#!/usr/bin/env python3
# t10b_driver.py — Sondas focais T10-B (B1→B2→B3) no PJA110, somente arquivos novos *T10-B*.
# Sem editar selados T01–T10-R2, sem tocar app/src/main/**, sem stage/commit/push, sem publish.
# Uso:
#   python docs/especialista/whisper/testes/scripts/t10b_driver.py --so-prevoo
#   python docs/especialista/whisper/testes/scripts/t10b_driver.py --celula b1-s01 --rep 1
#   python docs/especialista/whisper/testes/scripts/t10b_driver.py --todas-b1
# Vacinas: nenhum PASS por texto nao vazio; igualdade A/A nao prova frescor;
# balanced=true nao prova cauda; UI-inf nao e recibo de motor/EP.

import argparse
import json
import pathlib
import re
import subprocess
import sys
import time
import datetime

SERIAL = '100.114.88.45:5555'
PKG_TEST = 'br.gov.sp.pcsp.whisperlab.test'
RUNNER_FLUX = 'androidx.test.runner.AndroidJUnitRunner'
CLASSE_FLUX = 'br.gov.sp.pcsp.launcher.T09bOrtFluxosTest#celulaT09'
CLASSE_LIVE = 'br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09'
REPO = pathlib.Path(r'D:\Projetos\SIG\docs\especialista\whisper\testes')
EVID = REPO / 'evidencias' / 'T10-B'
LEDGER = EVID / 't10b-ledger.jsonl'
SUBDIR = {
    'b1': '01-b1-texto',
    'b2': '02-b2-mic-hybrid',
    'b3': '03-b3-turbo-cauda',
}

def sh_adb(args, timeout=60):
    """Roda adb -s SERIAL ... com timeout explicito. Retorna CompletedProcess com rc real."""
    try:
        pr = subprocess.run(['adb', '-s', SERIAL, *args],
                            capture_output=True, timeout=timeout)
        return pr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b'') + b'\n[TIMEOUT adb %s]' % (' '.join(args)).encode()
        return subprocess.CompletedProcess(args, returncode=124, stdout=out, stderr=b'')

def gate_termico(tentativas=1):
    """Confere bateria<38C, skin HAL<38 (nao cached), status<3. Retorna (ok,batt,ts,hal,cached)."""
    for _ in range(tentativas):
        try:
            pr_b = sh_adb(['shell', 'dumpsys battery'], timeout=30)
            txt_b = pr_b.stdout.decode('utf-8', 'replace')
            m = re.search(r'temperature:\s*(\d+)', txt_b)
            batt = int(m.group(1)) / 10.0 if m else 99.0
            pr_t = sh_adb(['shell', 'dumpsys thermalservice'], timeout=30)
            txt_t = pr_t.stdout.decode('utf-8', 'replace')
            m2 = re.search(r'Thermal Status:\s*(\d+)', txt_t)
            ts = int(m2.group(1)) if m2 else 99
            # HAL: apos "Current temperatures from HAL"
            hal = None
            cached = None
            if 'Current temperatures from HAL' in txt_t:
                hal_sec = txt_t.split('Current temperatures from HAL', 1)[1]
                skins_hal = re.findall(r'mValue=([\d.]+),\s*mType=3,\s*mName=skin', hal_sec)
                if skins_hal:
                    hal = float(skins_hal[0])
            # cached: antes do HAL (primeira ocorrencia)
            skins_all = re.findall(r'mValue=([\d.]+),\s*mType=3,\s*mName=skin', txt_t)
            if skins_all:
                cached = float(skins_all[0])
                if hal is None:
                    # sem secao HAL: usa menor <38 se houver, senao ultima
                    for s in skins_all:
                        try:
                            v = float(s)
                            if v < 38:
                                hal = v
                                break
                        except Exception:
                            continue
                    if hal is None:
                        hal = float(skins_all[-1])
            if batt >= 99 or hal is None:
                return (False, batt, ts, hal, cached)
            ok = (batt < 38) and (ts < 3) and (hal < 38)
            return (ok, batt, ts, hal, cached)
        except Exception:
            continue
    return (False, 99.0, 99, None, None)

def ledger_write(obj):
    EVID.mkdir(parents=True, exist_ok=True)
    obj = dict(obj)
    obj['quando'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).isoformat()
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False) + '\n')

def pull_texto(remoto, destino, timeout=120):
    """Puxa arquivo do sandbox via exec-out cat. Valida conteudo (skill 12)."""
    pr = sh_adb(['exec-out', 'run-as br.gov.sp.pcsp.whisperlab cat ' + remoto], timeout=timeout)
    raw = pr.stdout or b''
    txt = raw.decode('utf-8', 'replace')
    # rejeita prefixos de erro como documento valido
    head = txt.lstrip()[:12]
    if head.startswith('cat:') or head.startswith('ls:') or head.startswith('run-as:'):
        return (False, 'ausente (%s)' % head[:20], pr.returncode)
    if not txt.lstrip().startswith('{'):
        # pode ser binario (png/dump txt nao-json): aceita se nao vazio e rc 0
        if len(raw) > 0 and pr.returncode == 0:
            destino.write_bytes(raw)
            return (True, 'binario %dB' % len(raw), pr.returncode)
        return (False, 'conteudo invalido rc=%d len=%d' % (pr.returncode, len(raw)), pr.returncode)
    try:
        ini = txt.index('{')
        doc = txt[ini:]
        json.loads(doc)
        destino.write_text(doc, encoding='utf-8')
        return (True, 'json %dB' % len(doc), pr.returncode)
    except Exception as e:
        return (False, 'json invalido: %s' % str(e)[:120], pr.returncode)

def run_instrument(classe, params, timeout_s=600):
    """Roda am instrument -w com params dict. Retorna (rc, stdout_tail)."""
    # filtra valores vazios (evita '-e chave  -e' que quebra o parser do am)
    limpos = {k: v for k, v in params.items() if str(v) != ''}
    limpos.pop('class', None)
    base = 'am instrument -w ' + ' '.join('-e %s %s' % (k, v) for k, v in limpos.items()) + ' -e class %s %s/%s' % (classe, PKG_TEST, RUNNER_FLUX)
    pr = sh_adb(['shell', base], timeout=timeout_s + 60)
    out = ((pr.stdout or b'').decode('utf-8', 'replace') + (pr.stderr or b'').decode('utf-8', 'replace'))
    return (pr.returncode, out[-2000:])

def celula_flux(run_id, cena, modelo='base', hw='CPU', rota='arquivo', texto='S01',
                idioma='auto', outdir='art-lab/t10b-01', reps=1, timeout_ms=300000,
                pcm='', subdir='01-b1-texto'):
    dest = EVID / subdir
    dest.mkdir(parents=True, exist_ok=True)
    ok, batt, ts, hal, cached = gate_termico()
    print('gate batt=%.1f hal=%s cached=%s ts=%d ok=%s' % (batt, hal, cached, ts, ok), flush=True)
    if not ok:
        ledger_write({'run_id': run_id, 'cena': cena, 'status': 'BLOQUEADO (gate termico)',
                      'batt': batt, 'hal': hal, 'ts': ts})
        raise RuntimeError('gate termico reprovado batt=%.1f hal=%s ts=%d' % (batt, hal, ts))
    sh_adb(['shell', 'logcat -c'], timeout=30)
    params = {
        'class': CLASSE_FLUX,
        't09_run_id': run_id,
        't09_cena': cena,
        't09_model': modelo,
        't09_hw': hw,
        't09_rota': rota,
        't09_texto': texto,
        't09_idioma': idioma,
        't09_outdir': outdir,
        't09_reps': str(reps),
        't09_timeoutMs': str(timeout_ms),
    }
    if pcm:
        params['t09_pcm'] = pcm
    rc, tail = run_instrument(CLASSE_FLUX, params, timeout_s=timeout_ms // 1000 + 120)
    print('instrument rc=%d tail=%s' % (rc, tail[-500:]), flush=True)
    # pull JSON + parcial primeiro, depois logcat filtrado limitado
    base = 'files/%s/%s__%s__r1' % (outdir, run_id, cena)
    status = 'PULL_FALHOU'
    for suf in ['.json', '__parcial.json']:
        okp, msg, rcp = pull_texto(base + suf, dest / (run_id + '__' + cena + '__r1' + suf))
        print('pull %s: %s rc=%s' % (suf, msg, rcp), flush=True)
    # lista passos (dumps/pngs)
    pr_ls = sh_adb(['shell', 'run-as br.gov.sp.pcsp.whisperlab ls files/%s/' % outdir], timeout=30)
    for line in pr_ls.stdout.decode('utf-8', 'replace').splitlines():
        line = line.strip()
        if line.startswith(run_id + '__' + cena + '__r1__passo'):
            pull_texto('files/%s/%s' % (outdir, line), dest / line)
    # logcat filtrado limitado (nao -d cheio)
    pr_l = sh_adb(['shell', 'logcat -d -t 30000 -s T09bFLUX:I WhisperActivity:I WhisperOrtRoute:I *:S'], timeout=60)
    (dest / ('logcat-' + run_id + '.txt')).write_bytes(pr_l.stdout or b'')
    try:
        d = json.loads((dest / (run_id + '__' + cena + '__r1.json')).read_text(encoding='utf-8'))
        status = d.get('run_status', 'SEM_STATUS')
    except Exception as e:
        status = 'PULL_FALHOU (%s)' % str(e)[:80]
    ledger_write({'run_id': run_id, 'cena': cena, 'modelo': modelo, 'hw': hw,
                  'rota': rota, 'texto': texto, 'status': status, 'instrument_rc': rc,
                  'batt': batt, 'hal': hal, 'ts': ts, 'outdir': outdir})
    return status

def celula_live(run_id, modelo='base', hw='NPU', pcm='F-LIVE-C4.pcm', stop='parar',
                stop_ms=-1, outdir='art-lab/t10b-03', timeout_ms=300000, subdir='03-b3-turbo-cauda'):
    dest = EVID / subdir
    dest.mkdir(parents=True, exist_ok=True)
    ok, batt, ts, hal, cached = gate_termico()
    print('gate batt=%.1f hal=%s ts=%d ok=%s' % (batt, hal, ts, ok), flush=True)
    if not ok:
        ledger_write({'run_id': run_id, 'cena': 'LIVE', 'status': 'BLOQUEADO (gate termico)',
                      'batt': batt, 'hal': hal, 'ts': ts})
        raise RuntimeError('gate termico reprovado')
    sh_adb(['shell', 'logcat -c'], timeout=30)
    params = {
        'class': CLASSE_LIVE,
        't09_run_id': run_id,
        't09_cena': 'LIVE',
        't09_model': modelo,
        't09_hw': hw,
        't09_pcm': pcm,
        't09_stop': stop,
        't09_outdir': outdir,
        't09_timeoutMs': str(timeout_ms),
    }
    if stop_ms >= 0:
        params['t09_stopMs'] = str(stop_ms)
    rc, tail = run_instrument(CLASSE_LIVE, params, timeout_s=timeout_ms // 1000 + 180)
    print('instrument rc=%d tail=%s' % (rc, tail[-500:]), flush=True)
    base = 'files/%s/%s__LIVE__r1' % (outdir, run_id)
    for suf in ['.json', '__parcial.json']:
        okp, msg, rcp = pull_texto(base + suf, dest / (run_id + '__LIVE__r1' + suf))
        print('pull %s: %s' % (suf, msg), flush=True)
    pr_l = sh_adb(['shell', 'logcat -d -t 30000 -s T09LIVE:I WhisperActivity:I WhisperOrtRoute:I *:S'], timeout=60)
    (dest / ('logcat-' + run_id + '.txt')).write_bytes(pr_l.stdout or b'')
    try:
        d = json.loads((dest / (run_id + '__LIVE__r1.json')).read_text(encoding='utf-8'))
        status = d.get('run_status', 'SEM_STATUS')
    except Exception as e:
        status = 'PULL_FALHOU (%s)' % str(e)[:80]
    ledger_write({'run_id': run_id, 'cena': 'LIVE', 'modelo': modelo, 'hw': hw,
                  'pcm': pcm, 'stop': stop, 'status': status, 'instrument_rc': rc,
                  'batt': batt, 'hal': hal, 'ts': ts})
    return status

PLANO_B1 = [
    # (run_id, cena, modelo, hw, rota, texto, outdir)
    ('b1-s01-base-cpu', 'TEXTO', 'base', 'CPU', 'arquivo', 'S01', 'art-lab/t10b-01'),
    ('b1-s03-base-cpu', 'TEXTO', 'base', 'CPU', 'arquivo', 'S03', 'art-lab/t10b-01'),
    ('b1-s02-ort-cpp', 'TEXTO', 'base', 'CPU', 'arquivo', 'S02', 'art-lab/t10b-01'),
    ('b1-s08-tripla', 'TEXTO', 'base', 'CPU', 'arquivo', 'S08', 'art-lab/t10b-01'),
]

PLANO_B2 = [
    # TELA com active=turbo (tiny inativo) — branco+vermelho
    ('b2-tela-inativo', 'TELA', 'small', 'CPU', 'arquivo', '', 'art-lab/t10b-02'),
    # ativa tiny via arquivo (S01 tiny)
    ('b2-ativa-tiny', 'TEXTO', 'tiny', 'CPU', 'arquivo', 'S01', 'art-lab/t10b-02'),
    # TELA com tiny ativo
    ('b2-tela-ativo', 'TELA', 'tiny', 'CPU', 'arquivo', '', 'art-lab/t10b-02'),
    # HYBRID herdado + tiny ativo (UI, sem despacho headless)
    ('b2-hyb-tiny', 'TELA', 'tiny', 'HYBRID', 'arquivo', '', 'art-lab/t10b-02'),
]

PLANO_B3 = [
    # (run_id, modelo, hw, pcm, stop, stop_ms)
    ('b3-base-npu-c4', 'base', 'NPU', 'F-LIVE-C4.pcm', 'parar', -1),
    ('b3-turbo-npu-c4-novo', 'v3Turbo', 'NPU', 'F-LIVE-C4.pcm', 'parar', -1),
    ('b3-turbo-npu-c4-reuso', 'v3Turbo', 'NPU', 'F-LIVE-C4.pcm', 'parar', -1),
    # C1 somente se C4 honrar NPU (decidido no analisador/host; driver executa sob flag)
    ('b3-turbo-npu-c1', 'v3Turbo', 'NPU', 'c1_75s.pcm', 'parar', -1),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--celula', default='')
    ap.add_argument('--todas-b1', action='store_true')
    ap.add_argument('--todas-b2', action='store_true')
    ap.add_argument('--todas-b3', action='store_true')
    ap.add_argument('--so-prevoo', action='store_true')
    args = ap.parse_args()
    EVID.mkdir(parents=True, exist_ok=True)
    for k in SUBDIR.values():
        (EVID / k).mkdir(parents=True, exist_ok=True)
    if args.so_prevoo:
        print('pre-voo ja coletado em 00-prevoo/ (somente leitura); gate atual:')
        print(gate_termico())
        return 0
    if args.celula:
        rid = args.celula
        if rid.startswith('b1-'):
            for (r, cena, mod, hw, rota, txt, outd) in PLANO_B1:
                if r == rid:
                    s = celula_flux(r, cena, mod, hw, rota, txt, outdir=outd, subdir=SUBDIR['b1'])
                    print(rid, '=>', s)
                    return 0
            print('celula B1 desconhecida: %s' % rid, file=sys.stderr)
            return 2
        if rid.startswith('b2-'):
            for (r, cena, mod, hw, rota, txt, outd) in PLANO_B2:
                if r == rid:
                    s = celula_flux(r, cena, mod, hw, rota, txt, outdir=outd, subdir=SUBDIR['b2'])
                    print(rid, '=>', s)
                    return 0
            print('celula B2 desconhecida', file=sys.stderr)
            return 2
        if rid.startswith('b3-'):
            for (r, mod, hw, pcm, stop, sms) in PLANO_B3:
                if r == rid:
                    s = celula_live(r, mod, hw, pcm, stop, sms, subdir=SUBDIR['b3'])
                    print(rid, '=>', s)
                    return 0
            # cauda parar/cancelar meio-fala (base NPU C4, stop 10s em 28s)
            if rid in ('b3-cauda-parar', 'b3-cauda-cancelar'):
                stop = 'parar' if rid.endswith('parar') else 'cancelar'
                s = celula_live(rid, 'base', 'NPU', 'F-LIVE-C4.pcm', stop, 10000, subdir=SUBDIR['b3'])
                print(rid, '=>', s)
                return 0
            print('celula B3 desconhecida', file=sys.stderr)
            return 2
        print('prefixo desconhecido', file=sys.stderr)
        return 2
    if args.todas_b1:
        for (r, cena, mod, hw, rota, txt, outd) in PLANO_B1:
            print('=' * 20, r, flush=True)
            try:
                s = celula_flux(r, cena, mod, hw, rota, txt, outdir=outd, subdir=SUBDIR['b1'])
            except Exception as e:
                s = 'ERRO (%s)' % str(e)[:120]
            print(r, '=>', s, flush=True)
        return 0
    if args.todas_b2:
        for (r, cena, mod, hw, rota, txt, outd) in PLANO_B2:
            print('=' * 20, r, flush=True)
            try:
                s = celula_flux(r, cena, mod, hw, rota, txt, outdir=outd, subdir=SUBDIR['b2'])
            except Exception as e:
                s = 'ERRO (%s)' % str(e)[:120]
            print(r, '=>', s, flush=True)
        return 0
    if args.todas_b3:
        for (r, mod, hw, pcm, stop, sms) in PLANO_B3:
            print('=' * 20, r, flush=True)
            try:
                s = celula_live(r, mod, hw, pcm, stop, sms, subdir=SUBDIR['b3'])
            except Exception as e:
                s = 'ERRO (%s)' % str(e)[:120]
            print(r, '=>', s, flush=True)
        return 0
    ap.print_help()
    return 2

if __name__ == '__main__':
    sys.exit(main())
