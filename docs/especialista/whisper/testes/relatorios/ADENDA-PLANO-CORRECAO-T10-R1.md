# Adenda R1 ao plano de correção (sem código, sem defaults, sem release)

Catálogo mantido: **21 fichas** (`DEF-WCPP-001..014`, `DEF-ORT-001..007`) + IDs
legados. Diagnóstico separado de hipótese. Lab ≠ produção. Seis gates da
campanha futura; nesta R1 host os gates Android são **não aplicáveis** (não
rodados: sem build nesta rodada).

## O1 — integridade/roteamento

- `DEF-WCPP-002` (regra de coesão): sessão/geração/fixture atuais em **todas** as
  saídas (tela, arquivo, copiar, compartilhar, exportar). Em T03 não se viu tela
  ruim em job concluído no recorte; Exportar recuperou texto anterior após
  `Limpar`/mudança de rota (3/3). Limpar/cancelar/recriar deve invalidar/recuperar
  o estado correto do app; nunca tratar conteúdo global pré-existente do clipboard
  do Android como resultado novo. Não declarar ORT livre de stale (vínculo
  tela/arquivo do job atual em aberto).
- `DEF-WCPP-011` (invariância COMMITTED): sem o `COMMITTED` de `002` repetido;
  foco em não reescrever `committed` após `Parar`/rotação/recriar.
- `DEF-ORT-001` (ativação sem redownload): mesmo modelo/rota, pacote já instalado
  porém inativo → ação visível de **ativar/preparar na própria UI do mic**
  (sem redownload, sem depender do workaround Arquivo). Testar estado pronto +
  transcrição terminal do job atual; ausente/inválido com causa e caminho claros.
  Não premiar o bloqueio atual.
- `DEF-ORT-003` (HYBRID inválido): `HYBRID` inválido → **recusa explícita ou nova
  escolha explícita**, nunca CPU automático "com recibo". Recibo não legitima
  substituição de rota.
- `DEF-ORT-006` (rótulo do resumo): resumo reflete o **recibo** (rota efetiva
  medida); nunca legitimar fallback no rótulo.
- `DEF-ORT-007` (hipótese aberta): divergência NPU pedido/CPU efetivo observada
  (`b6-turbo-npu-c4`); separar seleção, admissão HTP, falha de início e
  transporte. `sem Ouvindo` + transporte perdido não é recusa por desenho; sem
  concluir leak ou causa térmica.

## O2 — erro/recusa/estabilidade (011/001/006/012/013 + ORT-002/005/007)

- Para cada ficha observável listar: RED (comportamento atual reproduzível),
  positivo/negativo/fronteira e GREEN (comportamento esperado), com regressões
  nos menores quando aplicável. Controles positivo/negativo e escopo de APK.

## O3 — qualidade/silêncio/polimento (003/004/005/010/014 + ORT-004)

- Silêncio 28/28 com texto (sistemático por modelo, `DEF-WCPP-014`): preservar
  observação sem creditar EP inferido. A/A não prova frescor; `balanced`/EOF não
  prova parada meio-fala.

## Gates da correção futura (todos obrigatórios por ficha)

1. `:app:testDebugUnitTest`
2. `:app:lintDebug`
3. `:app:assembleDebug`
4. `-PwhisperLab=true :app:assembleDebug`
5. `scripts/tests/validate-agent-harness.tests.ps1 -Quiet`
6. `scripts/check-module-map.ps1 -Quiet`

Nesta R1: gates Android **não aplicáveis** (host-only, sem build por ordem do
prompt). Sem promoção ou release. Critério de aceite por ficha: RED reproduzido
→ GREEN com regressão, controle positivo/negativo e escopo de APK documentados.
