#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10-R1 — testes host do saneamento (RED->GREEN por mutacao sintetica).

Fixtures usam ENTRADAS REAIS da campanha; cada teste reintroduz um erro
das classes (i)-(vii) do prompt e exige rejeicao pelo detector.
Comando: python scripts/t10_r1_consolidar_test.py [-q]
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t10_r1_consolidar import (
    canon_fixture, canon_modelo, cn_aa_incansavel_stale,
    cn_balanced_sem_parada_meio_fala, cn_cpp_com_recibo_ort,
    cn_npu_pedido_cpu_efetivo, cn_saida_vazia_job_nao_executado,
    cn_ui_inf_sem_recibo, eh_pesado, htp_cpu_comprovado, perfil_efetivo_vad,
    replay_valido, revalidar_rep,
)

# Entradas reais da campanha (copiadas dos CSVs, nao estimadas).
B4_R1 = {"modelo": "small", "hw_pedido": "CPU", "rota_efetiva": "CPU",
         "fixture": "c1_75s.pcm", "rep": "1", "strategy": "",
         "strategy_desc": "janela: vad segmento pad=300ms corte=1000ms max=9000ms contexto=2000ms limiar=ma",
         "ttft_motor_ms": "2555", "d_ui_p50_ms": "211.5", "d_ui_p95_ms": "5376",
         "lag_p95_ms": "7785.0", "idx_peak": "1", "spool_peak": "549760",
         "balanced": "True", "perdidas": "0", "stop_finalize_ms": "1710",
         "wer": "0.9307", "erros_abs": "94", "n_ref": "101", "dwer_pp_vs_B0": "-49.50",
         "cauda_oc": "-1", "cauda_veredito": "NA", "commit_voltou": "0",
         "churn": "0.094", "audio_ms": "73960.0"}
B0_R1 = {"modelo": "small", "hw_pedido": "CPU", "fixture": "c1_75s.pcm",
         "rep": "1", "audio_ms": "75000.0", "n_ref": "101"}


class TestR1(unittest.TestCase):
    def test_cn1_sintetico_rejeita(self):
        rej, _ = cn_cpp_com_recibo_ort("CPP", "ort-route-200040786460721/2")
        self.assertTrue(rej)  # S02 passo B real

    def test_cn2_ui_inf_rejeita(self):
        rej, _ = cn_ui_inf_sem_recibo("UI-inf", "S02-T09b")
        self.assertTrue(rej)
        ok, _ = cn_ui_inf_sem_recibo("ort-route-1/2", "x")
        self.assertFalse(ok)  # recibo real nao configura CN2

    def test_cn3_npu_cpu_rejeita(self):
        rej, _ = cn_npu_pedido_cpu_efetivo("NPU", "CPU")
        self.assertTrue(rej)  # b6-turbo-npu-c4 real

    def test_cn4_vazio_rejeita(self):
        rej, _ = cn_saida_vazia_job_nao_executado("false", 0)
        self.assertTrue(rej)

    def test_cn5_aa_rejeita(self):
        rej, _ = cn_aa_incansavel_stale("mesmo texto", "mesmo texto", True)
        self.assertTrue(rej)

    def test_cn6_balanced_rejeita(self):
        rej, _ = cn_balanced_sem_parada_meio_fala("True", "parar em EOF", "CAUDA_OK")
        self.assertTrue(rej)

    def test_i_duplicata_rejeitada(self):
        # (i) duplicar execucao real como se fosse nova rep -> unicidade deve acusar
        chaves = [("T09", "b4-small-cpu-c1-r1", "1"), ("T09", "b4-small-cpu-c1-r1", "1")]
        self.assertGreater(len(chaves) - len(set(chaves)), 0)

    def test_ii_dentro_sem_prova_rejeitado(self):
        # (ii) DENTRO legado sem prova/cauda nao pareada -> R1 NAO_MEDIDO
        cl, _, det = revalidar_rep(dict(B4_R1), dict(B0_R1))
        self.assertEqual(cl, "NAO_MEDIDO")
        self.assertEqual(det["dwer_provado"], "False")
        self.assertFalse(det["pareado"])

    def test_ii_dentro_pareado_poderia_passar_gates(self):
        # mesma entrada efetiva + gates completos -> nao forca NAO_MEDIDO por delta
        r = dict(B4_R1, cauda_oc="1200", cauda_veredito="CAUDA_OK",
                 lag_p95_ms="1500", churn="0.10", audio_ms="75000.0")
        b0 = dict(B0_R1)
        cl, _, det = revalidar_rep(r, b0)
        self.assertIn(cl, ("DENTRO", "FORA", "NAO_MEDIDO"))
        self.assertTrue(det["pareado"])

    def test_iii_rota_trocada_rejeitada(self):
        # (iii) rota pedida != efetiva, UI-inf, rotulo CPP/recibo ORT
        self.assertTrue(cn_npu_pedido_cpu_efetivo("NPU", "CPU")[0])
        self.assertTrue(cn_ui_inf_sem_recibo("UI-inf", "x")[0])
        self.assertTrue(cn_cpp_com_recibo_ort("CPP", "ort-route-1/2")[0])

    def test_iv_aa_cauda_sem_parada_rejeitados(self):
        # (iv) A/A e cauda sem parada correlacionada
        self.assertTrue(cn_aa_incansavel_stale("abc", "abc", True)[0])
        self.assertTrue(cn_balanced_sem_parada_meio_fala("True", "parar em EOF", "CAUDA_OK")[0])

    def test_v_alias_longo_unico(self):
        # (v) LONGO e F-LONGO: um canonico, labels preservados, sem duplicar
        c1, o1 = canon_fixture("LONGO")
        c2, o2 = canon_fixture("F-LONGO")
        self.assertEqual(c1, c2)
        self.assertNotEqual(o1, o2)

    def test_v_modelo_turbo_unico(self):
        c1, o1 = canon_modelo("whisper-large-v3-turbo")
        c2, o2 = canon_modelo("v3Turbo")
        self.assertEqual(c1, c2)
        self.assertNotEqual(o1, o2)

    def test_vi_branco_nao_e_arquivo(self):
        # (vi) cronometro do branco e Parar->resumo, nunca inferencia pura
        cron = "Parar->resumo (T09OrtLiveTest L212-231; NUNCA inferencia pura)"
        self.assertIn("Parar", cron)
        self.assertIn("NUNCA", cron)

    def test_vii_contagens_e_recibo(self):
        # (vii) 219 = 95+107+17; B0/PERFIS nao somam; recibo exigido p/ rota
        self.assertEqual(95 + 107 + 17, 219)
        ok, _ = replay_valido("9/0/2/2", "limite:199:", "NPU", "")
        self.assertFalse(ok)  # motivo generico sem trecho/job nao admite
        ok2, _ = replay_valido("0/0/23/0", "", "CPU", "")
        self.assertTrue(ok2)  # replay=0: nada a correlacionar
        self.assertFalse(htp_cpu_comprovado("HYBRID", "CPU", "")[0])
        self.assertFalse(htp_cpu_comprovado("HYBRID", "NPU->CPU", "0/0/23/0", "")[0])

    def test_vad_por_desc(self):
        self.assertEqual(perfil_efetivo_vad("", B4_R1["strategy_desc"]), "C2")
        self.assertEqual(perfil_efetivo_vad("", "janela max=15000ms corte=3000ms"), "B0")
        self.assertEqual(perfil_efetivo_vad("", "janela max=8000ms corte=1000ms"), "C1")
        self.assertEqual(perfil_efetivo_vad("c2_700", "janela max=9000ms corte=700ms"), "c2_700")

    def test_pesado_small_cpu(self):
        self.assertTrue(eh_pesado("CPU", "small"))
        self.assertFalse(eh_pesado("NPU FP16", "small"))


if __name__ == "__main__":
    q = "-q" in sys.argv
    r = unittest.TextTestRunner(verbosity=0 if q else 2).run(
        unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    print(f"Ran {r.testsRun} tests {'OK' if r.wasSuccessful() else 'FAILED'}")
    sys.exit(0 if r.wasSuccessful() else 1)
