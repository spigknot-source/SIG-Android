# Runbook — sonda neural única do Granite Lab (futura, após DUAS ordens)

**Status: NAO AUTORIZADO.** Este runbook descreve o que aconteceria se, e somente se, o
Gustavo emitir **duas ordens escritas, separadas e nao ambiguas**:

1. **ordem de leitura** — libera apenas `medir-leitura` (Trilha 3), com
   `sig-granite-e7r25-autorizacao-leitura/v1`, janela, trava, endpoint e serial exatos.
   Sem essa ordem, a leitura nem comeca.
2. **ordem neural** — libera a sonda neural única (1 `cell`). **Nao herda** da leitura:
   a leitura verde nao autoriza um unico forward.

PC verde (R25) **nao autoriza campo**. Nada neste documento foi executado: as ordens
existem apenas como modelo e o `cell` real continua recusado por injecao.

## 1. Pins preservados (conferir byte a byte antes de qualquer passo)

| Item | Valor |
|---|---|
| Aparelho | OnePlus 15 **CPH2747**, SoC **SM8850**, ABI **arm64-v8a** |
| APK | `e6r23/12`, SHA-256 `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` |
| Pacote | `br.gov.sp.pcsp.granitelab.e2r17` |
| Runtime | ORT **1.29.0** / QAIRT **v81** |
| Rota | H1-8 `pt_br_1550` — WAV SHA `25f1ade44f4649cd9f402b7a5edf002979b1ce0ec7258479a3155a10c95a31a8` |
| Geometria | T400→T400→T200 (400/400/129 frames, `pad` 0/0/71) |
| HTP | estrito, `disable_cpu_ep_fallback=1`, **sem fallback** |
| Projetor | CPU |
| Editor | `int8b-blk128`, CPU / **6 threads** |
| Preservacao | `PRESERVE`; **3 reparos desligados**; **6 escopos CTC** |

Qualquer divergencia de pin = **abortar** antes do `am start` (nao "ajustar" o pin).

## 2. Pre-condicoes de ambiente (medidas, nao presumidas)

Voo e H1 usam os MESMOS limites:

| Medida | Antes | Durante |
|---|---|---|
| AC | estavel, conectado | estavel, conectado |
| Bateria | **> 50 %** | **> 50 %** |
| Temperatura | **<= 36,0 °C** e **Δ <= 0,3 °C** entre primeiras amostras | **<= 36,0 °C** |
| Carga (`loadavg` 1 min) | **<= 12** | **<= 12** |
| `MemAvailable` | **>= 5.242.880 KiB** | **>= 1.048.576 KiB** |
| `VmHWM` | — | **<= 3.145.728 KiB** |

A leitura (`medir-leitura`) fornece essas medidas. Se qualquer uma falhar depois da
ordem neural, o aborto e imediato (secao 5).

## 3. Sequencia e limites (teto da ordem neural)

| Recurso | Teto |
|---|---|
| Janelas | **1** |
| Pre-voos | **2** |
| Reservas | **1** |
| Execucao | **1 COLD** |
| `runs` | **1** |
| Forwards | **3** |
| `adb forward` | **<= 3** |
| Duracao da celula | **<= 180 s** |
| `verify` | **0** |
| Warm-up | **0** |
| Retry | **0** |

Sequencia:

1. conferir pins e pre-condicoes (secao 1 e 2) — sem custo de forward;
2. abrir a janela (1) e prestar a trava por serial;
3. pre-voo (ate 2);
4. reserva (1) — **irreversivel**: falha antes do primeiro forward tambem a consome;
5. launch COLD (`am start -W`) — **1 emissao, sem retry**;
6. supervisao: amostras completas com intervalo entre FINS **<= 5,0 s**;
7. terminal: `done` **posterior** ao ultimo `out` e `COLD`+`running` observados antes de
   120 s;
8. coleta e parsing;
9. retirada (WAV + plano) e **feichamento** pelo protocolo
   (autoridade + confirmacao);
10. `am force-stop` por pacote, apenas se a ordem de contencao existir.

## 4. Criterios de aborto (qualquer um encerra a rodada, sem retry)

- pin divergente (APK, runtime, pacote, geometria, rota, editor, threads);
- temperatura > 36,0 °C, bateria <= 50 %, sem AC, carga > 12;
- `MemAvailable` abaixo do piso (antes **5.242.880 KiB**, durante **1.048.576 KiB**);
- intervalo entre fins de amostras **> 5,0 s** (causa `limite_amostra`);
- `-W` sem retorno util ate o prazo (causa `timeout`, nunca "launch falhou" generico);
- `done` sem `running`, ou `done` **antes** do ultimo `out`;
- foco de outra activity/pacote durante a carga;
- coletor morto (causa `coletor`);
- `boot_id` trocado no meio (sessao de boot invalida);
- retirada nao provada (bytes ausentes) ou fechamento nao persistido.

## 5. Queda do host: o que um HUMANO faz (sem recuperacao automatica)

**Nao existe recuperacao automatica — por decisao.** A R24/R25 recusam nova `cell`
enquanto o fechamento anterior nao estiver `persistido`; um orfao no aparelho **nao**
autoriza relancar.

Procedimento humano, nesta ordem:

1. **Pare.** Nao rode `cell`, nao limpe arquivos, nao devolva reserva, nao toque no
   aparelho com outro agente.
2. Rode `reentrada --host <host> --nonce <nonce>` (passiva, zero efeitos): ela le o
   journal e o ledger e diz `persistido`, `pendente`, `indeterminado`, `ilegivel` ou
   `conflito`.
3. Se **`indeterminado`** (autoridade visivel sem confirmacao): **proibido afirmar
   closure**. A rodada fecha como `indeterminado`.
4. O processo orfao no aparelho: um humano decide, com a ordem de **contencao** em maos,
   entre (a) `am force-stop <pacote>` — que mata o **pacote inteiro**, nao "o processo
   desta sessao" — ou (b) deixar morrer naturalmente. Nenhuma das duas e automatica.
5. Registrar entrada manual na trilha do adaptador (`tipo=forcestop_manual`,
   `autor=humano`, `motivo`, `nonce`) — ela e **duravel antes do efeito**.
6. So depois de `persistido` (ou de decisao humana registrada sobre o `indeterminado`)
   uma nova rodada pode ser pedida — com **ordem nova**.

## 6. Como reportar `indeterminado`

O relatorio expoe os dois estados separados e nunca os colapsa:

```
closure_execucao : true|false      (o que o escritor viu nesta execucao)
fecho_reaberto   : persistido|pendente|indeterminado|ilegivel|conflito   (bytes)
closure          : true SOMENTE com as duas leituras fechando
rc               : 0 aceito | 1 nao fechado | 2 recusado antes de qualquer efeito
proxima_cell     : bloqueada enquanto closure != true
```

Regras de redacao:

- `indeterminado` **nunca** vira "falhou" nem "ok": e estado proprio;
- divergencia execucao×releitura => `proibido_afirmar_closure = true`; o MD nao pode
  escrever "closure fechado";
- efeitos contados na borda do adaptador: `am start`, push, publicacao, `rm`,
  `force-stop` — sempre como numeros, nunca como adjetivos.

## 7. O que a sonda poderia e nao poderia afirmar

**Poderia:** rota (T400→T400→T200), cronologia (COLD → primeira saida → `done`),
contencao (o que foi parado e quando), retirada (bytes ausentes em cada pai).

**Nao poderia:** qualidade agregada (WER/CER), equivalencia CPU×HTP com uma celula,
promocao de APK ou pacote nativo, **F01** (886 forwards projetados, 202 revisoes
humanas pendentes), e "o ambiente estava saudavel" — so as medidas pontuais do voo.
