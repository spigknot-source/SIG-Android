import subprocess, json, time, pathlib
SERIAL = '100.114.88.45:5555'
PKG_TEST = 'br.gov.sp.pcsp.whisperlab.test'
RUNNER = 'androidx.test.runner.AndroidJUnitRunner'
CLASSE = 'br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09'
REPO = pathlib.Path(r'D:\Projetos\SIG\docs\especialista\whisper\testes')
EVID = REPO / 'evidencias' / 'T09b' / '07-perfis'
EVID.mkdir(parents=True, exist_ok=True)
LEDGER = REPO / 'evidencias' / 'T09b' / 't09b-ledger.jsonl'

def sh(*args, timeout=60):
    return subprocess.run(['adb','-s',SERIAL,*args], capture_output=True, timeout=timeout)

def gate(tentativas=5):
    import re
    for i in range(tentativas):
        try:
            b = sh('shell','dumpsys battery', timeout=30).stdout.decode()
            t = next((l for l in b.splitlines() if 'temperature' in l), '')
            batt = int(t.split(':')[1].strip())/10 if ':' in t else 99
            th = sh('shell','dumpsys thermalservice', timeout=30).stdout.decode()
            m = re.search(r'Thermal Status:\s*(\d+)', th)
            ts = int(m.group(1)) if m else 99
            skins = re.findall(r'mValue=([\d.]+),\s*mType=3,\s*mName=skin', th)
            hal = None
            for s in skins:
                try:
                    v = float(s)
                    if v < 38:
                        hal = v
                        break
                except: pass
            if hal is None and skins:
                hal = float(skins[-1])
            if batt == 99 or hal is None:
                raise ValueError(f'leitura incompleta batt={batt} hal={hal}')
            return ((batt < 38) and (ts < 3) and (hal < 38)), batt, ts, hal
        except Exception as e:
            print(f'gate tentativa {i+1} falhou ({e}), esperando 60s', flush=True)
            time.sleep(60)
    return False, 99, 99, 99.0

def run_cell(run_id, model, hw, pcm, strategy, timeout_ms=600000):
    ok, batt, ts, hal = gate()
    print(f'gate batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
    if not ok:
        print('GATE FALHOU, pausa termica 240s', flush=True)
        time.sleep(240)
        ok, batt, ts, hal = gate()
        print(f'gate2 batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
        if not ok:
            raise RuntimeError('gate termico reprovado')
    sh('shell','logcat -c', timeout=30)
    parts = [f'-e t09_run_id {run_id}', '-e t09_cena LIVE', f'-e t09_model {model}',
             f'-e t09_hw {hw}', f'-e t09_pcm {pcm}', f'-e t09_stop parar',
             '-e t09_outdir art-lab/t09b-07', '-e t09_reps 1', f'-e t09_timeoutMs {timeout_ms}']
    if strategy:
        parts.insert(5, f'-e t09_strategy {strategy}')
    extras = ' '.join(parts)
    cmd = ['shell', f'am instrument -w {extras} {PKG_TEST}/{RUNNER}']
    print('CMD:', run_id, model, hw, pcm, strategy or 'default', flush=True)
    # NUNCA capture_output no instrument: teste live verboso enche o pipe
    # de 64KB e o runner trava escrevendo (deadlock); vai para arquivo.
    inst_log = EVID / f'instrument-{run_id}.log'
    with open(inst_log, 'wb') as fl:
        pr = subprocess.run(['adb','-s',SERIAL,*cmd], stdout=fl, stderr=subprocess.STDOUT,
                            timeout=timeout_ms//1000+300)
    try:
        out = inst_log.read_bytes().decode('utf-8','replace')
    except Exception:
        out = ''
    print(out[-400:], flush=True)
    tag = f'{run_id}__LIVE__r1'
    base = f'files/art-lab/t09b-07/{tag}'
    for suf in ['.json','__parcial.json']:
        try:
            pr2 = sh('exec-out','run-as br.gov.sp.pcsp.whisperlab cat '+base+suf, timeout=180)
            txt = pr2.stdout.decode('utf-8','replace')
            txt = txt[txt.index('{'):]
            (EVID/f'{tag}{suf}').write_text(txt, encoding='utf-8')
        except Exception as e:
            print('pull falhou', suf, e, flush=True)
    # Drive JSONL (art-lab raiz) + amostras (outdir) — telemetria do ao vivo.
    for dev, host in [(f'files/art-lab/{tag}.jsonl', f'{run_id}.jsonl'),
                      (f'files/art-lab/t09b-07/{tag}__amostras.jsonl', f'{run_id}__amostras.jsonl')]:
        try:
            pr2 = sh('exec-out','run-as br.gov.sp.pcsp.whisperlab cat '+dev, timeout=180)
            (EVID/host).write_bytes(pr2.stdout or b'')
            print('pull ok', host, (EVID/host).stat().st_size, flush=True)
        except Exception as e:
            print('pull falhou', host, e, flush=True)
    pr5 = sh('shell','logcat -d -t 60000', timeout=180)
    (EVID/f'logcat-{run_id}.txt').write_bytes(pr5.stdout or b'')
    try:
        d = json.loads((EVID/f'{run_id}__LIVE__r1.json').read_text(encoding='utf-8'))
        status = d.get('run_status')
    except Exception:
        status = 'PULL_FALHOU'
    with open(LEDGER,'a',encoding='utf-8') as f:
        f.write(json.dumps({'run_id':run_id,'cena':'LIVE','bloco':'07','status':status,'batt':batt,'hal':hal,'ts':ts,'quando':time.strftime('%Y-%m-%dT%H:%M:%S%z')},ensure_ascii=False)+'\n')
    if hal is not None and hal > 36.0:
        print(f'hal={hal} > 36: pausa termica 120s', flush=True)
        time.sleep(120)
    return status

if __name__ == '__main__':
    import sys
    plano = []
    for mo in ['base', 'v3Turbo']:
        for fx in ['c1_75s.pcm', 'F-LIVE-C5.pcm']:
            for st in ['c1', 'c2_700']:
                for rep in [1, 2]:
                    tag = 'c1' if fx.startswith('c1') else 'c5'
                    plano.append((f'b7-{mo}-{tag}-{st}-r{rep}', mo, 'NPU', fx, st))
    only = sys.argv[1:] or None
    if only:
        plano = [p for p in plano if p[0] in only]
    for rid, mo, hw, pcm, st in plano:
        print('='*20, rid, flush=True)
        try:
            # turbo NPU: compilacao HTP fria leva 10-20 min (T09b 21:24-21:48);
            # timeout curto mataria a compilacao (falso "hang").
            r = run_cell(rid, mo, hw, pcm, st, timeout_ms=(1500000 if mo == 'v3Turbo' else 600000))
        except RuntimeError as e:
            print(rid, 'GATE:', e, flush=True)
            r = 'GATE_FALHOU'
        print(rid, '=>', r, flush=True)
