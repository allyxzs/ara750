# ARA 750 — Py Flaky Hunter

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo ARA 750">

**Testes instáveis caçados e domados: a rede de borboletas só fecha em quem alterna — quem sempre falha está quebrado, não é flaky.**

O ARA 750 lê o histórico de execuções da sua suíte (JSON, só stdlib do Python) e mede a instabilidade de verdade: quantas vezes o resultado **virou** (passou→falhou ou falhou→passou) entre execuções consecutivas. Daí saem a **taxa de flakiness** (viradas ÷ transições), a taxa de falha, um placar de risco, a tendência (melhorando/piorando), a **quarentena sugerida** (instável com ≥3 viradas ou flakiness ≥30%) e a **causa provável** — tempo, rede, ordem/estado compartilhado ou aleatoriedade — inferida dos sinais nas mensagens de erro e da correlação com a duração das falhas, com confiança explícita. Determinístico e 100% local.

![print da clareira de caça](assets/print.png)

## Exemplo real (demo)

`./bin/ara750 demo` analisa `exemplo/historico.json` (6 testes, 50 execuções fictícias):

```text
Caçada: 6 teste(s), 50 execuções · falha geral 32.0% · 4 instável(is), 1 quebrado(s)
Veredito: 3 teste(s) na rede: quarentena já
  ✓✗✓✓✗✓✗✓✓✗   test_checkout_pix: instável · flakiness 78% (7 viradas em 10) · falha 40% · risco 65
      causa provável: tempo (timeout/espera) (confiança 100%) · tendência estável · ação: quarentena sugerida
  ✓✗✗✓✓✗✓✓     test_upload_foto: instável · flakiness 57% (4 viradas em 8) · falha 38% · risco 50
      causa provável: rede (conexão/serviço externo) (confiança 100%) · tendência melhorando · ação: quarentena sugerida
  ✓✓✗✓✓✓✗✓✓✓   test_login_sessao: instável · flakiness 44% (4 viradas em 10) · falha 20% · risco 36
      causa provável: ordem/estado compartilhado entre testes (confiança 100%) · tendência estável · ação: quarentena sugerida
  ✓✓✓✗✓✓✓✓     test_busca_ordenacao: instável · flakiness 29% (2 viradas em 8) · falha 12% · risco 23
      causa provável: aleatoriedade sem seed fixa (confiança 100%) · tendência melhorando · ação: vigiar de perto
  ✗✗✗✗✗✗       test_relatorio_mensal: quebrado · flakiness 0% (0 viradas em 6) · falha 100% · risco 100
      causa provável: inconclusivo — sem sinal claro nas mensagens (confiança 0%) · tendência estável · ação: corrigir de verdade (não é flaky)
  ✓✓✓✓✓✓✓✓     test_carrinho_total: estável · flakiness 0% (0 viradas em 8) · falha 0% · risco 0
Quarentena sugerida: test_checkout_pix, test_upload_foto, test_login_sessao
```

Classificação: **estável** (nunca falhou), **quebrado** (sempre falha — corrigir, quarentena só esconderia o bug) e **instável** (alterna; quarentena se ≥3 viradas ou flakiness ≥30%, senão vigilância). Resultados aceitos: `passou/falhou/erro/pulado` (e aliases `passed/failed/error/skipped`); pulados ficam fora da conta e `erro` conta como falha.

![gráfico das redes de caça](assets/grafico.svg)

## Como rodar (CLI)

Requer Python 3.10+ (só biblioteca padrão).

```bash
./bin/ara750 demo                        # caçada determinística de exemplo
./bin/ara750 analisar historico.json     # analisa um histórico
cat historico.json | ./bin/ara750 analisar   # ou pelo stdin
./bin/ara750 analisar --json historico.json  # JSON p/ CI (lista de quarentena)
./bin/ara750 grafico assets/grafico.svg  # regenera o SVG (determinístico)
./bin/ara750 serve                       # interface web local
./bin/ara750 --version
```

Formato do histórico (o campo `erro` alimenta a causa provável; `quando` ordena a trilha):

```json
{"execucoes": [
  {"teste": "test_checkout_pix", "resultado": "falhou", "duracao_ms": 6800,
   "quando": "2026-12-10T09:00:00", "erro": "TimeoutError: aguardando pix"}
]}
```

Atalho aceito: `{"testes": {"test_x": ["passou", "falhou", "passou"]}}`.

## Interface web

`./bin/ara750 serve` abre a **clareira de caça** em <http://127.0.0.1:7500>: cada teste é uma etiqueta de espécime presa com percevejo, com a rede de borboletas ao lado (malha mais densa = mais flaky), a trilha de pegadas ✓/✗ das execuções, carimbo de QUARENTENA/QUEBRADO/DOMADO e um diário de caça para colar outro histórico.

API JSON (só localhost):

- `GET /api/health` → `{"ok":true,"agente":"ara750","versao":"1.0.0","porta":7500}`
- `GET /api/demo` → relatório da demo
- `POST /api/analisar` com o histórico JSON → relatório completo (inclui `quarentena`)

## Testes

```bash
make test    # python3 -m unittest discover -s tests -v
make check   # testes + gráfico byte a byte + demo + exemplo
```

## Privacidade

Tudo roda localmente: sem rede externa, sem CDN, sem telemetria e sem dependências. O servidor escuta só em `127.0.0.1:7500` e o histórico da sua suíte nunca sai da máquina. A causa provável é uma heurística sobre as mensagens — um ponto de partida para a investigação, não um diagnóstico fechado.

## Licença

MIT © 2026 allyxzs. Família ARA 7xx — Engenharia & Qualidade.
