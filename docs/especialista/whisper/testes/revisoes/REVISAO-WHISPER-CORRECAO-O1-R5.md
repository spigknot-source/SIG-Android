# REVISÃO — O1-R5 · `DEF-WCPP-016`, pendências medíveis e fechamento da Onda O1

**Veredito: aceita. A Onda O1 está `ACEITA_NO_LAB`.** As 10 fichas da O1 mais as duas que nasceram nela (`DEF-WCPP-015` e `016`) estão corrigidas no lab, com RED → GREEN, os 6 gates verdes e a matriz de aceite gerada pela evidência: **58 `PASS` / 0 `FAIL` / 3 `NAO_MEDIDO`**, e os 3 estão na lista fechada "por desenho". **Lab ≠ produção.** Nada foi commitado nem publicado.

## 1. Verificação independente

- Relatório no repositório idêntico ao anexo (SHA `90e1a7e3…`).
- [MANIFESTO-O1-R5](../manifestos/MANIFESTO-O1-R5.sha256): **231/231**. O único arquivo fora do selo é `gates/validar-manifesto.txt`, a saída da própria validação, gravada depois do selo. Isso é aceitável.
- [Matriz final](../evidencias/O1-R5/matriz-aceite-O1-final.csv): 61 linhas, 0 origens inexistentes. As 10 linhas que a revisão O1-R4 §3 refutou agora estão medidas, e a única exceção restante (`DEF-ORT-008` × modelos menores × NPU) é a que a revisão aceitou.
- Reexecutei na mesma árvore ([registro](../evidencias/O1-R5-revisao/reexecucao-revisao-O1-R5.txt)), e tudo saiu com `EXIT=0`:
  - as 5 suítes do committer (19 testes, 0 falhas);
  - `o1_matriz_aceite_test.py` (16 testes);
  - harness;
  - `check-module-map`.
- **Causa do `DEF-WCPP-016` provada, e não era nenhuma das minhas duas hipóteses.** A captura da `timeline` refutou a hipótese (a), porque as protegidas foram decididas corretamente, e a (b), com `fora_de_ordem_tempo=0`. O defeito é um **aliasing de retenção**: os mesmos objetos-palavra eram donos de duas regiões. O primeiro dreno os movia para o fim, e o segundo os deixava também no meio. A correção é mínima e localizada: `holdRegionLocked` só retém palavras que ainda não estão retidas. A captura nova é no-op com o `CommitCapture` desligado. Depois da correção: **0 reescritas em 5 831 comparações**.
- **Achado de instrumento que vale para toda a campanha.** O amostrador lia o texto e o `committed_end` em dois blocos diferentes da main, e o par rasgado **escondia** reescritas (o falso-verde da rep B). Por isso, as medições "0 reescritas" da O1-R3 (J3) e da O1-R4 (K5 `tiny`) foram feitas com um medidor capaz de mascarar o defeito. **A L2 refez as quatro combinações com leitura atômica e deu 0 em todas.** Assim, o fechamento do `DEF-WCPP-011` está apoiado na medição nova, não na antiga.

## 2. Ressalvas (não bloqueiam)

1. **Commit alheio no meio da rodada.** O `7566d95` (conversor de vídeo, 28/11 19:34) tem 16 arquivos, nenhum do Whisper, e o `MODULE-MAP.md` ganhou +3 linhas, só do conversor. **O código da Onda O1 inteira continua não commitado na árvore de trabalho.** Esse é um risco operacional real: outra integração com backup/restore do WIP pode atropelá-lo. A integração precisa de decisão (§3).
2. O patch trocou o KDoc de `cancel` (várias linhas) por uma linha só, sem mudança de comportamento.
3. Na L3 (branco CPP), 9 tentativas de instrumento foram superadas antes do verde, por causa de reserva e teardown do turbo. O relatório atribui o problema ao runner. Fica a observação para a O2: com o `v3Turbo` no branco, um teardown lento seguido de destroy prematuro deixava a admissão seguinte recusada em silêncio. Se isso acontecer pela UI real, é defeito de produto.

## 3. Decisão e próximos passos

- **Onda O1: `ACEITA_NO_LAB`.** As fichas `DEF-ORT-001`, `003`, `006`/`009` e `008` e as `DEF-WCPP-002`, `007`, `008`, `009`, `011`, `015` e `016` estão `CORRIGIDA_NO_LAB`.
- **Antes da O2, o Gustavo precisa decidir:**
  1. **Integração:** commitar o código da O1 numa branch própria (por exemplo, `whisper/o1`), com o gate do repositório e o WIP alheio preservado (backup+restore com hash, como no `UPDATE.md`), para tirar a O1 do risco do item 2.1.
  2. **Copiar durante o ao vivo:** recusar, como hoje, ou criar um "Copiar parcial" explícito.
  3. **`saida.json` em produção:** hoje só no lab.
  4. **Botão Exportar:** aparece quando existe sessão exportável.
  5. **APK de produção:** só por decisão separada.
- **O2 (erros explícitos, recusas e estabilidade):** ainda não liberada. Fichas previstas:
  - as 7 do [plano R2](../relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md): `DEF-WCPP-001`, `006`, `012` e `013`, e `DEF-ORT-002`, `005` e `007`;
  - mais 3 vindas da campanha de correção:
    - a memória de falhas da HTP, que precisa ser visível, expirar e oferecer "tentar NPU de novo";
    - `NPU` sem pacote caindo em `CPU` sem aviso;
    - a admissão do branco `v3Turbo` depois de teardown lento (§2.3), se for reproduzida pela UI.
