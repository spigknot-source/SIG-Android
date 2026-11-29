# Granite Lab — E7 R87: restituir controle e acc0 com o estado de partida já comprovado

Primeiro crie `todo_write`: conferir as fontes e a nova autorização; repetir a leitura; restituir só o que ainda divergir; comprovar os dois SHAs finais; selar. **F10 · tentativa `E7-R87-20261128` · esta ordem não é autorização de acesso.** A autorização da R86 **não vale aqui**. Antes de qualquer ADB, inclusive leitura, exija nova confirmação escrita de Gustavo com janela exclusiva vigente no CPH2747 `100.108.27.64:5555`, para inspecionar e restituir o pacote `br.gov.sp.pcsp.granitelab.e2r17` e o grafo acc0 pelos SHAs da tabela. Sem ela, entregue `bloqueada_em_recurso` sem ADB. Leia o [parecer R86](<../pareceres/PARECER-E7-R86-20261128.md>).

**Não instalar o candidato R84.** Esta rodada não lança o app, não envia WAV nem plano novo, não faz inferência, benchmark, A ou B, e não toca no Whisper nem no SIG de produção.

## 1. Pins e estado de partida esperado

| Artefato | Origem local | Bytes | SHA-256 alvo | Estado lido na R86 |
|---|---|---:|---|---|
| APK controle `e6r23/12` | [backup R23](<D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/host/apk-instalado-r23.apk>) | 11.195.563 | `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` | R81 `4bb0e8d32b30d4c00547c1682221a853975fe3e7f4e24d083d9709a44bcc5cd2` |
| Grafo acc0 | [original R42](<D:/Projetos/granite-lab/build/E7-R42-resultados-20261125/host/modelos/editor-int8b-blk128.onnx>) | 2.221.414 | `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` | acc4 `68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68` |

O grafo fica na raiz externa `/sdcard/Android/data/br.gov.sp.pcsp.granitelab.e2r17/files/granite_nar_models/granite-4.1-nar-llm-int8b-blk128.onnx`, confirmada na R86. O `.data` não é tocado. Confira localmente o tamanho e o SHA completo das duas origens antes da janela; qualquer divergência bloqueia.

## 2. Procedimento

1. Siga as regras de trava, pré-voo e exclusividade da [R86 §1](<PROMPT-GRANITE-E7-R86-20261128.md#L5-L14>). **Gate de escrita:** `AC powered: true` e `temperature` ≤ 360 no `dumpsys battery`, lido imediatamente antes de **cada** escrita. A espera é passiva: até **30 min**, com uma leitura a cada ≥5 min. Não mude carga, tela, `stayon` nem processos para resfriar o aparelho. Se o gate não passar no prazo, libere a trava e entregue `parcial`.
2. Repita a leitura: `pm path`, tamanho e `sha256sum` do `base.apk`, e tamanho e SHA do grafo externo. Se o estado diferir da tabela e não for o alvo, pare sem escrever. Se um dos dois já estiver no alvo, não o toque.
3. **APK:** `adb -s 100.108.27.64:5555 install -r` com o backup pinado, preservando os dados. Se houver recusa (assinatura, downgrade ou permissão), registre a mensagem e não desinstale, não use `-d` e não limpe dados. **Grafo:** faça o push para staging no mesmo filesystem do destino e confira tamanho e SHA do arquivo staged. Depois, `mv` atômico sobre o destino, ajustando permissões só desse arquivo para leitura pelo app. Não use `chmod -R` e não mexa nos outros 16 arquivos. Sem retry automático. Em caso de sucesso parcial, registre o estado de cada artefato e pare.
4. **Prova final:** resolva de novo o `pm path` e o caminho do grafo e leia tamanho e SHA de **ambos** no aparelho. Só declare `restaurado` se os dois baterem com o alvo. Libere apenas a própria trava, inclusive em aborto.

## 3. Entrega

Siga o formato da [R86 §3](<PROMPT-GRANITE-E7-R86-20261128.md#L23-L25>), com o prefixo `E7-R87`:

- brutos em `D:/Projetos/granite-lab/build/E7-R87-resultados-20261128/`;
- relatório em `relatorios/E7-R87-RELATORIO.md`;
- evidências em `evidencias/E7-R87/`: autorização nova, trava, leituras pré, de cada gate térmico e pós, comandos com RC, `E7-R87-report.json` (schema v3 + `FormatChecker`, positivo e negativo) e manifesto com o JSON na primeira linha e o Markdown coberto.

Entregue mesmo se bloqueada. UTF-8 estrito. Esta rodada mede só custódia. **Mesmo com a restituição comprovada, o portão A depende de outra ordem e de outra autorização.**
