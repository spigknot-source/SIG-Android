import subprocess, json, time, pathlib
SERIAL = '100.114.88.45:5555'
PKG_TEST = 'br.gov.sp.pcsp.whisperlab.test'
RUNNER = 'androidx.test.runner.AndroidJUnitRunner'
CLASSE = 'br.gov.sp.pcsp.launcher.T09bOrtFluxosTest#celulaT09'
REPO = pathlib.Path(r'D:\Projetos\SIG\docs\especialista\whisper\testes')
EVID = REPO / 'evidencias' / 'T09b' / '09-silencio'
EVID.mkdir(parents=True, exist_ok=True)
LEDGER = REPO / 'evidencias' / 'T09b' / 't09b-ledger.jsonl'

def sh(*args, timeout=60):
    return subprocess.run(['adb','-s',SERIAL,*args], capture_output=True, timeout=timeout)

def gate():
    b = sh('shell','dumpsys battery', timeout=30).stdout.decode()
    import re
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
    return ((batt < 38) and (ts < 3) and (hal is not None and hal < 38)), batt, ts, hal

def run_cell(run_id, model, hw, rota, pcm='F-SILENCIO', timeout_ms=900000):
    ok, batt, ts, hal = gate()
    print(f'gate batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
    if not ok:
        time.sleep(60)
        ok, batt, ts, hal = gate()
        print(f'gate2 batt={batt} thermal={ts} hal={hal} ok={ok}', flush=True)
        if not ok:
            raise RuntimeError('gate termico reprovado')
    sh('shell','logcat -c', timeout=30)
    cmd = ['shell', f'am instrument -w -e class {CLASSE} -e t09_run_id {run_id} -e t09_cena SILENCIO -e t09_model {model} -e t09_hw {hw} -e t09_pcm {pcm} -e t09_rota {rota} -e t09_outdir art-lab/t09b-09 -e t09_reps 1 -e t09_timeoutMs {timeout_ms} {PKG_TEST}/{RUNNER}']
    print('CMD:', run_id, model, hw, rota, flush=True)
    pr = subprocess.run(['adb','-s',SERIAL,*cmd], capture_output=True, timeout=timeout_ms//1000+300)
    out = (pr.stdout or b'').decode('utf-8','replace')
    print(out[-300:], flush=True)
    base = f'files/art-lab/t09b-09/{run_id}__SILENCIO__r1'
    for suf in ['.json','__parcial.json']:
        try:
            pr2 = sh('exec-out','run-as br.gov.sp.pcsp.whisperlab cat '+base+suf, timeout=120)
            txt = pr2.stdout.decode('utf-8','replace')
            txt = txt[txt.index('{'):]
            (EVID/f'{run_id}__SILENCIO__r1{suf}').write_text(txt, encoding='utf-8')
        except Exception as e:
            print('pull falhou', suf, e, flush=True)
    pr5 = sh('shell','logcat -d -t 60000', timeout=120)
    (EVID/f'logcat-{run_id}.txt').write_bytes(pr5.stdout or b'')
    try:
        d = json.loads((EVID/f'{run_id}__SILENCIO__r1.json').read_text(encoding='utf-8'))
        status = d.get('run_status')
    except Exception:
        status = 'PULL_FALHOU'
    with open(LEDGER,'a',encoding='utf-8') as f:
        f.write(json.dumps({'run_id':run_id,'cena':'SILENCIO','modelo':model,'hw':hw,'rota':rota,'status':status,'batt':batt,'hal':hal,'ts':ts,'quando':time.strftime('%Y-%m-%dT%H:%M:%S%z')},ensure_ascii=False)+'\n')
    return status

if __name__ == '__main__':
    plano = []
    for mo in ['tiny','base','small','v3Turbo']:
        for hw in ['CPU','NPU']:
            for rep in [1,2]:
                plano.append((f'b9-{mo}-{hw.lower()}-arq-r{rep}', mo, hw, 'arquivo'))
    for mo in ['tiny','base','small','v3Turbo']:
        for hw in ['CPU','NPU']:
            plano.append((f'b9-{mo}-{hw.lower()}-bra-r1', mo, hw, 'branco'))
    for mo in ['tiny','base']:
        for hw in ['CPU','NPU']:
            plano.append((f'b9-{mo}-{hw.lower()}-ver-r1', mo, hw, 'vermelho'))
    import sys
    only = sys.argv[1:] or None
    if only:
        plano = [p for p in plano if p[0] in only]
    for rid, mo, hw, rota in plano:
        print('='*20, rid, flush=True)
        st = run_cell(rid, mo, hw, rota)
        print(rid, '=>', st, flush=True)
