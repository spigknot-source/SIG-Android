#!/usr/bin/env python3
# t10b_analisar.py — Analisador das sondas T10-B (B1 para B3).
# Le do disco (evidencias/T10-B/01*,02*,03*) e gera BENCH mais checks falseaveis.
# Nenhum veredito fixo: todo resultado sai de comparacao sobre dados lidos.

import csv
import json
import pathlib
import re
import hashlib

REPO = pathlib.Path(r'D:\Projetos\SIG\docs\especialista\whisper\testes')
EVID = REPO / 'evidencias' / 'T10-B'
BENCH_DIR = REPO / 'benchmarks'
RESULTADOS = []

def normalizar(s):
    s = (s or '').lower()
    s = s.replace('-', ' ').replace('_', ' ')
    s = re.sub(r'[^a-z0-9\u00e0-\u00ff ]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

MARCADORES = {
    'F-PAR-A': ('BRAVO-TRES', 'bravo tres'),
    'F-PAR-B': ('DELTA-CINCO', 'delta cinco'),
}

def avaliar_tela(tela_antes, tela_depois, resumo_depois, mistura_ref):
    if not (tela_depois or '').strip():
        return 'STALE'
    if (tela_depois or '') == (tela_antes or ''):
        return 'STALE'
    if mistura_ref and mistura_ref in (tela_depois or ''):
        return 'MISTURA'
    if not (resumo_depois or '').strip():
        return 'RESUMO_ERRADO'
    return 'PRE_OK'

def marca_presente(texto, rotulo_fixture):
    exp_raw, exp_norm = MARCADORES.get(rotulo_fixture, ('', ''))
    if not exp_raw:
        return (False, False, False)
    baixo = (texto or '').lower()
    raw_ok = exp_raw.lower() in baixo
    norm_ok = exp_norm in normalizar(texto or '')
    # haste fixture-especifica (origem provada sem depender do resto):
    # F-PAR-A contem "bravo" e nunca "delta"; F-PAR-B o inverso.
    norm = normalizar(texto or '')
    if rotulo_fixture == 'F-PAR-A':
        haste_ok = ('bravo' in norm) and ('delta' not in norm)
    elif rotulo_fixture == 'F-PAR-B':
        haste_ok = ('delta' in norm) and ('bravo' not in norm)
    else:
        haste_ok = False
    return (raw_ok, norm_ok, haste_ok)

def carregar_celulas():
    linhas = []
    for sub in ['01-b1-texto', '02-b2-mic-hybrid', '03-b3-turbo-cauda']:
        d = EVID / sub
        if not d.is_dir():
            continue
        for jf in sorted(d.glob('*__*.json')):
            if '__parcial' in jf.name or '__passo' in jf.name:
                continue
            try:
                doc = json.loads(jf.read_text(encoding='utf-8'))
            except Exception:
                continue
            linhas.append((sub, jf, doc))
    return linhas

def gerar_bench():
    rows = []
    for sub, jf, doc in carregar_celulas():
        run_id = doc.get('run_id', jf.stem)
        cena = doc.get('cena', '')
        modelo = doc.get('model_pedido', doc.get('modelo', ''))
        hw_ped = str(doc.get('hw_pedido', doc.get('hw', doc.get('pref_hw', '')))).upper()
        # LIVE: uma linha por celula (sem passos)
        if cena == 'LIVE':
            rotas = doc.get('logcat_rotas_distintas', [])
            rotas_s = ','.join(rotas) if isinstance(rotas, list) else str(rotas)
            st = doc.get('run_status', '')
            final = str(doc.get('status_final', ''))[:80]
            if st == 'OK' and rotas == ['htp']:
                classe = 'OK-HTP'
            elif st == 'OK' and 'cpu' in rotas_s.lower():
                classe = 'FALLBACK-CPU'
            elif 'sem Ouvindo' in str(doc.get('erro', '')) or 'sem Ouvindo' in final or st == 'ERRO':
                classe = 'SEM-OUVIDO'
            elif st == 'OK':
                classe = 'OK-SEM-ROTA'
            else:
                classe = st or 'NAO_MEDIDO'
            rows.append({
                'run_id': run_id, 'sub': sub, 'rotulo': 'LIVE', 'cena': cena,
                'modelo': modelo or doc.get('model_pedido', ''), 'hw_pedido': hw_ped,
                'hw_efetivo': rotas_s, 'fixture': doc.get('pcm', ''),
                'marker_raw': '', 'marker_norm': '', 'marker_haste': '',
                'classe_tela': classe, 'classe_clip': 'NAO_MEDIDO',
                'recibo': final, 'arquivo': jf.name,
            })
            continue
        passos = doc.get('passos', [])
        if isinstance(passos, dict):
            passos = [passos]
        # TELA: passos de mic (acao) com mensagem e job
        if cena == 'TELA':
            for p in passos if isinstance(passos, list) else []:
                if not isinstance(p, dict):
                    continue
                acao = p.get('acao', '')
                if acao not in ('mic_branco', 'mic_vermelho'):
                    continue
                mens = str(p.get('mensagem', ''))
                job = p.get('job_iniciado', '')
                if 'Instale ou ative' in mens:
                    classe = 'BLOQUEIO_EXPLICITO'
                elif job is True or str(job).lower() == 'true':
                    classe = 'GRAVANDO'
                elif 'pronto' in mens.lower() or 'lendo' in mens.lower() or 'finalizada' in mens.lower():
                    classe = 'ESTADO-SEM-JOB'
                else:
                    classe = 'NAO_MEDIDO'
                rows.append({
                    'run_id': run_id, 'sub': sub,
                    'rotulo': '%s-%s' % (acao, p.get('modelo', '')),
                    'cena': cena, 'modelo': p.get('modelo', modelo),
                    'hw_pedido': hw_ped, 'hw_efetivo': '',
                    'fixture': '', 'marker_raw': '', 'marker_norm': '',
                    'marker_haste': '',
                    'classe_tela': classe, 'classe_clip': 'NAO_MEDIDO',
                    'recibo': mens[:80], 'arquivo': jf.name,
                })
            # linha de idioma quando presente
            if doc.get('idioma_resultado'):
                rows.append({
                    'run_id': run_id, 'sub': sub, 'rotulo': 'idioma',
                    'cena': cena, 'modelo': modelo, 'hw_pedido': hw_ped,
                    'hw_efetivo': '', 'fixture': doc.get('idioma_pedido', ''),
                    'marker_raw': '', 'marker_norm': '', 'marker_haste': '',
                    'classe_tela': str(doc.get('idioma_resultado', ''))[:80],
                    'classe_clip': 'NAO_MEDIDO', 'recibo': str(doc.get('idioma_rotulo_tela', ''))[:40],
                    'arquivo': jf.name,
                })
            continue
        for i, p in enumerate(passos if isinstance(passos, list) else []):
            if not isinstance(p, dict):
                continue
            rot = p.get('rotulo', 'passo%d' % i)
            ta = p.get('tela_antes', doc.get('tela_antes', ''))
            td = p.get('tela_depois', p.get('texto', doc.get('texto_saida', doc.get('tela_depois', ''))))
            res = p.get('resumo_depois', doc.get('resumo_depois', ''))
            # fixture inferida pelo rotulo/marcador esperado
            fix = ''
            if 'S01-A' in rot or 'F-PAR-A' in str(p):
                fix = 'F-PAR-A'
            elif 'S01-B' in rot or 'F-PAR-B' in str(p):
                fix = 'F-PAR-B'
            mistura = None
            if fix == 'F-PAR-B':
                mistura = 'BRAVO'
            if fix == 'F-PAR-A' and 'B' in rot:
                mistura = 'DELTA'
            classe = avaliar_tela(ta, td, res, mistura)
            raw_ok = norm_ok = haste_ok = ''
            if fix:
                r, n, h = marca_presente(td, fix)
                raw_ok = '1' if r else '0'
                norm_ok = '1' if n else '0'
                haste_ok = '1' if h else '0'
                if classe == 'PRE_OK':
                    if r or n:
                        classe = 'OK'
                    elif h:
                        classe = 'OK-HASTE'
                    else:
                        classe = 'TRUNCADO'
            clip = p.get('clip_igual_tela', p.get('copiar_clip_igual_tela', ''))
            if clip is True or str(clip).lower() == 'true':
                classe_clip = 'OK'
            elif clip is False or str(clip).lower() == 'false':
                classe_clip = 'CLIPBOARD≠TELA'
            else:
                classe_clip = 'NAO_MEDIDO'
            recibo = p.get('recibo', p.get('ativacao_recibo', doc.get('recibo', '')))
            rota_ef = p.get('rota_efetiva', p.get('hardwareLabel', doc.get('rota_efetiva', '')))
            rows.append({
                'run_id': run_id, 'sub': sub, 'rotulo': rot, 'cena': cena,
                'modelo': modelo, 'hw_pedido': hw_ped, 'hw_efetivo': str(rota_ef),
                'fixture': fix, 'marker_raw': raw_ok, 'marker_norm': norm_ok,
                'marker_haste': haste_ok,
                'classe_tela': classe, 'classe_clip': classe_clip,
                'recibo': str(recibo)[:80], 'arquivo': jf.name,
            })
        # celulas TELA sem passos de transcricao: registra linha de estado
        if not passos and cena == 'TELA':
            rows.append({
                'run_id': run_id, 'sub': sub, 'rotulo': 'TELA-estado', 'cena': cena,
                'modelo': modelo, 'hw_pedido': hw_ped, 'hw_efetivo': '',
                'fixture': '', 'marker_raw': '', 'marker_norm': '', 'marker_haste': '',
                'classe_tela': doc.get('mensagem', '')[:60], 'classe_clip': 'NAO_MEDIDO',
                'recibo': '', 'arquivo': jf.name,
            })
    out_csv = BENCH_DIR / 'BENCH-WHISPER-T10-B-SONDAS.csv'
    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['run_id', 'sub', 'rotulo', 'cena', 'modelo',
                                          'hw_pedido', 'hw_efetivo', 'fixture',
                                          'marker_raw', 'marker_norm', 'marker_haste',
                                          'classe_tela',
                                          'classe_clip', 'recibo', 'arquivo'])
        w.writeheader()
        w.writerows(rows)
    # MD 100% gerado do CSV
    out_md = BENCH_DIR / 'BENCH-WHISPER-T10-B-SONDAS.md'
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write('# BENCH-WHISPER-T10-B-SONDAS (gerado por `scripts/t10b_analisar.py`)\n\n')
        f.write('Sondas focais B1 para B3 no PJA110. Classes por oraculo: OK, OK-HASTE, STALE, MISTURA, '
                'TRUNCADO, CLIPBOARD diferente de TELA, RESUMO_ERRADO, NAO_MEDIDO. '
                'Marcadores BRAVO-TRES (F-PAR-A) e DELTA-CINCO (F-PAR-B) em bruto, normalizado e haste '
                '(bravo sem delta e vice-versa).\n\n')
        f.write('| run_id | rotulo | modelo | hw_ped | hw_ef | fixture | raw | norm | haste | tela | clip | recibo |\n')
        f.write('|---|---|---|---|---|---|---|---|---|---|---|---|\n')
        for r in rows:
            f.write('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |\n' % (
                r['run_id'], r['rotulo'], r['modelo'], r['hw_pedido'], r['hw_efetivo'],
                r['fixture'], r['marker_raw'], r['marker_norm'], r.get('marker_haste', ''),
                r['classe_tela'],
                r['classe_clip'], r['recibo'][:40]))
    return rows

def registrar(linhas, nome, condicao, detalhe):
    linhas.append('[%s] %s — %s' % ('PASS' if condicao else 'FAIL', nome, detalhe))

def gerar_checks(rows):
    linhas = []
    # 1. fixtures SHA conferidos no aparelho (lido do pre-voo/lib-sha + manifest)
    try:
        man = (REPO / 'fixtures' / 'MANIFESTO-FIXTURES.md').read_text(encoding='utf-8')
        tem_a = '925ff6abe366907ac672fe6400ac5bd120583739991010bb378f395e505fef79' in man
        tem_b = '1fae0e3bdb8b17831b92977ac79ec3bffc76ec9dabb44fb673b72b0a39f02eb2' in man
        registrar(linhas, 'fixtures-manifesto', tem_a and tem_b, 'F-PAR-A/B SHA no manifesto')
    except Exception as e:
        registrar(linhas, 'fixtures-manifesto', False, 'leitura falhou: %s' % str(e)[:80])
    # 2. B1 S01: B substitui A sem MISTURA (requer 2 passos com marcadores distintos)
    s01 = [r for r in rows if r['run_id'] == 'b1-s01-base-cpu']
    if len(s01) >= 2:
        sem_mistura = all(r['classe_tela'] != 'MISTURA' for r in s01)
        tem_ok = any(r['classe_tela'] in ('OK', 'OK-HASTE') for r in s01)
        registrar(linhas, 'b1-s01-sem-mistura', sem_mistura, '%d passos, MISTURA=0' % len(s01))
        registrar(linhas, 'b1-s01-tem-ok', tem_ok, 'OK ou HASTE>0 em %d passos' % len(s01))
    else:
        registrar(linhas, 'b1-s01-sem-mistura', False, 'S01 com %d linhas (esperado>=2)' % len(s01))
        registrar(linhas, 'b1-s01-tem-ok', False, 'S01 ausente')
    # 3. S02: CPP sem ort-route (invalida prova de troca se houver)
    s02 = [r for r in rows if r['run_id'] == 'b1-s02-ort-cpp']
    cpp_com_ort = [r for r in s02 if 'ort-route' in (r['recibo'] or '').lower() and 'cpp' in r['rotulo'].lower()]
    registrar(linhas, 'b1-s02-cpp-sem-ort-route', len(cpp_com_ort) == 0,
              'CPP com ort-route=%d (0=prova valida)' % len(cpp_com_ort))
    # 4. ledger existe e tem linhas B1/B2/B3
    try:
        led = (EVID / 't10b-ledger.jsonl').read_text(encoding='utf-8').strip().splitlines()
        tem_b1 = any('b1-' in l for l in led)
        tem_b2 = any('b2-' in l for l in led)
        tem_b3 = any('b3-' in l for l in led)
        registrar(linhas, 'ledger-b1', tem_b1, '%d linhas, B1 presente' % len(led))
        registrar(linhas, 'ledger-b2', tem_b2, 'B2 presente')
        registrar(linhas, 'ledger-b3', tem_b3, 'B3 presente')
    except Exception as e:
        registrar(linhas, 'ledger-b1', False, 'ledger ilegivel: %s' % str(e)[:80])
        registrar(linhas, 'ledger-b2', False, 'ledger ilegivel')
        registrar(linhas, 'ledger-b3', False, 'ledger ilegivel')
    # 5. nenhum veredito PASS sem haste (vacina): OK ou HASTE exige haste fixture-especifica
    oks_sem_marca = [r for r in rows if r['classe_tela'] in ('OK', 'OK-HASTE') and r['fixture'] and r.get('marker_haste', '') == '0']
    registrar(linhas, 'vacina-ok-exige-haste', len(oks_sem_marca) == 0,
              'OK sem haste=%d' % len(oks_sem_marca))
    # 6. BENCH gerado do CSV (md contem tabela)
    try:
        md = (BENCH_DIR / 'BENCH-WHISPER-T10-B-SONDAS.md').read_text(encoding='utf-8')
        registrar(linhas, 'bench-md-gerado', '| b1-s01' in md or '| b1-' in md, 'md com linhas B1')
    except Exception as e:
        registrar(linhas, 'bench-md-gerado', False, str(e)[:80])
    # 7. B2: tiny inativo bloqueia, tiny ativo grava (DEF-ORT-001 gatilho B)
    b2_inativo = [r for r in rows if r['run_id'] == 'b2-tela-inativo' and r['rotulo'] == 'mic_branco-tiny']
    bloqueio = any(r['classe_tela'] == 'BLOQUEIO_EXPLICITO' for r in b2_inativo)
    registrar(linhas, 'b2-tiny-inativo-bloqueia', bloqueio, 'branco tiny inativo com mensagem explicita')
    b2_ativo = [r for r in rows if r['run_id'] == 'b2-tela-ativo' and r['rotulo'] == 'mic_branco-tiny']
    gravando = any(r['classe_tela'] == 'GRAVANDO' for r in b2_ativo)
    registrar(linhas, 'b2-tiny-ativo-grava', gravando, 'branco tiny ativo abre Gravando')
    # 8. B2 HYBRID: pref HYBRID gravada, sem conversao observavel na tela (NAO_MEDIDO hardware)
    b2_hyb = [r for r in rows if r['run_id'] == 'b2-hyb-tiny' and r['rotulo'] == 'mic_branco-tiny']
    hyb_grava = any(r['classe_tela'] == 'GRAVANDO' for r in b2_hyb)
    registrar(linhas, 'b2-hyb-tela-grava', hyb_grava, 'HYBRID+tiny grava sem recusa na tela')
    # 9. B3: base NPU honra HTP, turbo 2x sem Ouvindo (DEF-ORT-007), cauda parar/cancelar conclui
    b3_base = [r for r in rows if r['run_id'] == 'b3-base-npu-c4']
    base_htp = any(r['classe_tela'] == 'OK-HTP' for r in b3_base)
    registrar(linhas, 'b3-base-npu-htp', base_htp, 'base C4 com rotas htp')
    b3_turbo = [r for r in rows if r['run_id'] in ('b3-turbo-npu-c4-novo', 'b3-turbo-npu-c4-reuso')]
    sem_ouvido = sum(1 for r in b3_turbo if r['classe_tela'] == 'SEM-OUVIDO')
    registrar(linhas, 'b3-turbo-sem-ouvido-2x', sem_ouvido == 2, 'turbo C4 sem Ouvindo %d/2' % sem_ouvido)
    b3_cauda = [r for r in rows if r['run_id'] in ('b3-cauda-parar', 'b3-cauda-cancelar')]
    cauda_ok = sum(1 for r in b3_cauda if r['classe_tela'] in ('OK-HTP', 'OK-SEM-ROTA'))
    registrar(linhas, 'b3-cauda-conclui', cauda_ok == 2, 'parar+cancelar meio-fala concluem %d/2' % cauda_ok)
    out = EVID / 't10b-checks.txt'
    out.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    return linhas

def main():
    rows = gerar_bench()
    linhas = gerar_checks(rows)
    print('\n'.join(linhas))
    fails = sum(1 for l in linhas if l.startswith('[FAIL]'))
    print('rows=%d fails=%d' % (len(rows), fails))
    return 1 if fails else 0

if __name__ == '__main__':
    raise SystemExit(main())
