"""Página web do ARA 750: clareira de caça com rede de borboletas e pegadas."""

import json

from .core import dados_demo, relatorio_demo


def pagina_html():
    demo = json.dumps(dados_demo(), ensure_ascii=False)
    rel = relatorio_demo()
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 750 · Py Flaky Hunter</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family: Georgia, 'Times New Roman', serif; color:#3d3423;
         background:#dfe3c8 radial-gradient(ellipse at 20% 0%, #f2edd6 0, transparent 55%),
                    radial-gradient(ellipse at 90% 100%, #c9d2a8 0, transparent 50%); }}
  .clareira {{ max-width:1060px; margin:0 auto; padding:28px 20px 60px; position:relative; }}
  /* pegadas atravessando a clareira */
  .trilha {{ position:absolute; inset:0; pointer-events:none; opacity:.5; }}
  .trilha span {{ position:absolute; font-size:20px; transform:rotate(-18deg); }}
  header {{ display:flex; gap:22px; align-items:center; flex-wrap:wrap; }}
  .rede {{ width:118px; height:118px; flex:0 0 auto; }}
  h1 {{ margin:0; font-size:40px; letter-spacing:.5px; }}
  h1 small {{ display:block; font-size:16px; color:#6b5d3f; font-style:italic; font-weight:normal; }}
  .placa {{ background:#7a5a33; color:#f7f1dc; border-radius:6px; padding:10px 16px;
            box-shadow:0 3px 0 #5d4426; font-size:17px; }}
  .placa b {{ color:#ffd98a; }}
  section {{ margin-top:26px; }}
  h2 {{ font-size:21px; border-bottom:2px dashed #a99a6d; padding-bottom:6px; }}
  .armadilhas {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:16px; }}
  .etiqueta {{ background:#f7f2df; border:1px solid #cbbd8f; border-radius:4px;
               padding:14px 16px 12px; position:relative; box-shadow:2px 3px 0 rgba(93,68,38,.25);
               transform:rotate(-.6deg); }}
  .etiqueta:nth-child(even) {{ transform:rotate(.7deg); }}
  .etiqueta::before {{ content:""; position:absolute; top:-9px; left:50%; width:16px; height:16px;
               margin-left:-8px; border-radius:50%; background:#b3541e;
               box-shadow:inset 0 -3px 4px rgba(0,0,0,.35); }}
  .etiqueta.instavel {{ border-top:6px solid #b3541e; }}
  .etiqueta.quebrado {{ border-top:6px solid #8c2f2f; }}
  .etiqueta.estavel {{ border-top:6px solid #4a6b3a; }}
  .etiqueta h3 {{ margin:4px 0 6px; font-family:ui-monospace,Menlo,monospace; font-size:16px; word-break:break-all; }}
  .aro {{ float:right; width:74px; height:74px; border-radius:50%; margin:2px 0 6px 10px;
          display:flex; align-items:center; justify-content:center; text-align:center;
          font-size:13px; line-height:1.15; color:#3d3423; }}
  .pegadas {{ font-family:ui-monospace,Menlo,monospace; font-size:18px; letter-spacing:3px; }}
  .pegadas .ok {{ color:#4a6b3a; }} .pegadas .x {{ color:#b3541e; }}
  .meta {{ font-size:14.5px; color:#5c4f35; line-height:1.5; }}
  .carimbo {{ display:inline-block; border:2px solid #b3541e; color:#b3541e; border-radius:4px;
              padding:1px 8px; font-weight:bold; transform:rotate(-3deg); text-transform:uppercase;
              font-size:12.5px; letter-spacing:1px; }}
  .carimbo.verde {{ border-color:#4a6b3a; color:#4a6b3a; }}
  .carimbo.vermelho {{ border-color:#8c2f2f; color:#8c2f2f; }}
  textarea {{ width:100%; min-height:150px; font-family:ui-monospace,Menlo,monospace; font-size:13px;
              background:#fbf8ec; border:1px solid #cbbd8f; border-radius:6px; padding:10px; }}
  button {{ font-family:inherit; font-size:17px; background:#4a6b3a; color:#f7f1dc; border:0;
            border-radius:6px; padding:10px 20px; cursor:pointer; box-shadow:0 3px 0 #354e2a; }}
  button:hover {{ background:#557a43; }}
  #erro {{ color:#8c2f2f; font-weight:bold; }}
  footer {{ margin-top:36px; font-size:13.5px; color:#6b5d3f; font-style:italic; }}
</style>
</head>
<body>
<div class="clareira">
  <div class="trilha" aria-hidden="true">
    <span style="left:4%;top:180px">🐾</span><span style="left:12%;top:250px">🐾</span>
    <span style="left:7%;top:330px">🐾</span><span style="right:6%;top:210px">🐾</span>
    <span style="right:13%;top:300px">🐾</span><span style="right:5%;top:400px">🐾</span>
  </div>
  <header>
    <svg class="rede" viewBox="0 0 120 120" aria-label="rede de borboletas">
      <line x1="18" y1="112" x2="62" y2="58" stroke="#7a5a33" stroke-width="8" stroke-linecap="round"/>
      <circle cx="76" cy="42" r="36" fill="rgba(247,242,223,.65)" stroke="#b3541e" stroke-width="5"/>
      <path d="M48 24 Q76 42 104 24 M44 44 Q76 60 108 44 M52 64 Q76 76 100 64
               M60 12 Q66 42 58 72 M80 8 Q82 42 80 76 M98 16 Q92 44 98 68"
            fill="none" stroke="#b3541e" stroke-width="1.6" opacity=".65"/>
      <text x="76" y="50" text-anchor="middle" font-size="24">🦋</text>
    </svg>
    <div>
      <h1>ARA 750 · Py Flaky Hunter
        <small>testes instáveis caçados e domados — a rede só fecha em quem alterna</small></h1>
    </div>
    <div class="placa" id="placa"></div>
  </header>

  <section>
    <h2>🪤 Armadilhas armadas <span id="veredito"></span></h2>
    <div class="armadilhas" id="armadilhas"></div>
  </section>

  <section>
    <h2>📜 Diário de caça — cole o histórico (JSON)</h2>
    <p class="meta">Formato: <code>{{"execucoes":[{{"teste":"test_x","resultado":"passou|falhou",
       "duracao_ms":1200,"quando":"2026-12-10T09:00:00","erro":"TimeoutError: ..."}}]}}</code>
       ou o atalho <code>{{"testes":{{"test_x":["passou","falhou"]}}}}</code>.</p>
    <textarea id="historico" spellcheck="false"></textarea>
    <p><button id="cacada">Armar armadilha e caçar</button> <span id="erro"></span></p>
  </section>
  <footer>Clareira local em 127.0.0.1:7500 — nenhum histórico sai da máquina, sem CDN, sem telemetria.
    Teste que sempre falha está quebrado, não instável: quarentena é só para quem alterna.</footer>
</div>
<script>
const DEMO = {demo};
const $ = id => document.getElementById(id);
function aro(t) {{
  const pct = Math.round(t.taxa_flakiness * 100);
  const cor = t.classificacao === 'instável' ? '#b3541e'
            : t.classificacao === 'quebrado' ? '#8c2f2f' : '#4a6b3a';
  return `<div class="aro" title="taxa de flakiness" style="border:5px solid ${{cor}};
    background:repeating-linear-gradient(45deg, rgba(179,84,30,.18) 0 2px, transparent 2px 9px),
               repeating-linear-gradient(-45deg, rgba(179,84,30,.18) 0 2px, transparent 2px 9px),
               #f7f2df"><span><b>${{pct}}%</b><br>flaky</span></div>`;
}}
function carimbo(t) {{
  if (t.quarentena) return '<span class="carimbo">quarentena</span>';
  if (t.classificacao === 'quebrado') return '<span class="carimbo vermelho">quebrado</span>';
  if (t.classificacao === 'estável') return '<span class="carimbo verde">domado</span>';
  return '<span class="carimbo">vigiar</span>';
}}
function render(rel) {{
  $('placa').innerHTML = `<b>${{rel.instaveis}}</b> instável(is) · <b>${{rel.quebrados}}</b> quebrado(s)<br>` +
    `<b>${{rel.quarentena.length}}</b> na rede (quarentena) · falha geral ${{(rel.taxa_falha_geral*100).toFixed(1)}}%`;
  $('veredito').textContent = '— ' + rel.veredito;
  $('armadilhas').innerHTML = rel.testes.map(t => `
    <article class="etiqueta ${{t.classificacao.replace('á','a')}}">
      ${{aro(t)}}
      <h3>${{t.teste}}</h3>
      <div class="pegadas">${{[...t.pegadas].map(p =>
        `<span class="${{p === '✓' ? 'ok' : 'x'}}">${{p}}</span>`).join('')}}</div>
      <p class="meta">${{t.classificacao}} · ${{t.viradas}} viradas em ${{t.passou + t.falhou}} execuções
        · falha ${{Math.round(t.taxa_falha*100)}}% · risco ${{t.risco}} · tendência ${{t.tendencia}}<br>
        causa provável: <b>${{t.causa_provavel.rotulo}}</b>
        ${{t.causa_provavel.confianca_pct ? `(confiança ${{Math.round(t.causa_provavel.confianca_pct)}}%)` : ''}}<br>
        ação: ${{t.acao}}</p>
      ${{carimbo(t)}}
    </article>`).join('');
}}
async function cacar() {{
  $('erro').textContent = '';
  try {{
    const dados = JSON.parse($('historico').value);
    const r = await fetch('/api/analisar', {{method:'POST',
      headers:{{'Content-Type':'application/json'}}, body: JSON.stringify(dados)}});
    const rel = await r.json();
    if (!r.ok) throw new Error(rel.erro || r.status);
    render(rel);
  }} catch (e) {{ $('erro').textContent = 'A armadilha falhou: ' + e.message; }}
}}
$('historico').value = JSON.stringify(DEMO, null, 1);
$('cacada').addEventListener('click', cacar);
render({json.dumps(rel, ensure_ascii=False)});
</script>
</body>
</html>
"""
