"""Núcleo do ARA 750 — Py Flaky Hunter.

Recebe o histórico de execuções de testes (JSON), agrupa por teste e
mede a instabilidade de verdade: quantas vezes o resultado *virou*
(passou→falhou ou falhou→passou) entre execuções consecutivas no mesmo
código. Um teste que sempre falha está quebrado, não instável; um que
alterna é flaky e merece quarentena. A causa provável sai de sinais nas
mensagens de erro (tempo, ordem/estado, rede, aleatoriedade) e da
correlação com a duração das execuções que falharam.

Tudo determinístico, só biblioteca padrão, nada sai da máquina.
"""

import json
from collections import Counter, defaultdict

# ---------------------------------------------------------------- dados demo

_SEQUENCIAS_DEMO = [
    # (teste, resultados, erro típico, duração base ms)
    ("test_checkout_pix",
     "PFPPFPFPPF", "TimeoutError: aguardando confirmação do pix", 4200),
    ("test_upload_foto",
     "PFFPPFPP", "ConnectionResetError: rede caiu no upload", 3100),
    ("test_login_sessao",
     "PPFPPPFPPP", "AssertionError: sessão de outro teste vazou (estado compartilhado)", 900),
    ("test_busca_ordenacao",
     "PPPFPPPP", "AssertionError: resultado muda com seed aleatória", 640),
    ("test_relatorio_mensal",
     "FFFFFF", "AssertionError: total esperado 1200, veio 0", 1500),
    ("test_carrinho_total",
     "PPPPPPPP", "", 380),
]


def dados_demo():
    """Histórico fictício fixo (referência 2026-12-10), determinístico."""
    execucoes = []
    for teste, sequencia, erro, base in _SEQUENCIAS_DEMO:
        for i, letra in enumerate(sequencia):
            falhou = letra == "F"
            execucoes.append({
                "teste": teste,
                "resultado": "falhou" if falhou else "passou",
                "duracao_ms": base + (2600 if falhou and "Timeout" in erro else 0) + i * 37,
                "quando": f"2026-12-{1 + i:02d}T09:00:00",
                "erro": erro if falhou else "",
                "ordem": i + 1,
            })
    execucoes.sort(key=lambda e: (e["quando"], e["teste"]))
    return {"execucoes": execucoes}


# ------------------------------------------------------------- normalização

_ALIASES = {
    "passou": "passou", "pass": "passou", "passed": "passou", "ok": "passou",
    "sucesso": "passou", "verde": "passou",
    "falhou": "falhou", "fail": "falhou", "failed": "falhou", "failure": "falhou",
    "vermelho": "falhou",
    "erro": "erro", "error": "erro",
    "pulado": "pulado", "skip": "pulado", "skipped": "pulado", "ignorado": "pulado",
}


def normalizar_resultado(valor):
    chave = str(valor or "").strip().lower()
    if chave not in _ALIASES:
        raise ValueError(f"resultado desconhecido: {valor!r} "
                         "(use passou/falhou/erro/pulado)")
    return _ALIASES[chave]


def extrair_execucoes(dados):
    """Aceita {"execucoes": [...]}, uma lista pura ou {"testes": {...}}."""
    if isinstance(dados, list):
        bruto = dados
    elif isinstance(dados, dict) and isinstance(dados.get("execucoes"), list):
        bruto = dados["execucoes"]
    elif isinstance(dados, dict) and isinstance(dados.get("testes"), dict):
        bruto = []
        for teste, resultados in dados["testes"].items():
            for i, r in enumerate(resultados):
                bruto.append({"teste": teste, "resultado": r, "ordem": i + 1})
    else:
        raise ValueError('esperado {"execucoes": [...]}, uma lista de execuções '
                         'ou {"testes": {"nome": ["passou", ...]}}')
    execucoes = []
    for item in bruto:
        if not isinstance(item, dict) or not str(item.get("teste", "")).strip():
            raise ValueError("cada execução precisa de um campo 'teste'")
        execucoes.append({
            "teste": str(item["teste"]).strip(),
            "resultado": normalizar_resultado(item.get("resultado")),
            "duracao_ms": float(item.get("duracao_ms") or 0),
            "quando": str(item.get("quando") or ""),
            "erro": str(item.get("erro") or ""),
            "ordem": item.get("ordem"),
        })
    return execucoes


# ------------------------------------------------------------ causa provável

_SINAIS = [
    ("tempo", ["timeout", "timed out", "sleep", "aguardando", "deadline",
               "relógio", "relogio", "expirou", "lento"]),
    ("rede", ["connection", "conexão", "conexao", "rede", "socket", "dns",
              "http", "502", "503", "reset by peer", "unreachable"]),
    ("ordem/estado", ["estado compartilhado", "ordem", "vazou", "fixture",
                      "banco sujo", "cache", "global", "paralelo", "race"]),
    ("aleatoriedade", ["aleatóri", "aleatori", "random", "seed", "sorteio",
                       "uuid", "shuffle"]),
]

_ROTULO_CAUSA = {
    "tempo": "tempo (timeout/espera)",
    "rede": "rede (conexão/serviço externo)",
    "ordem/estado": "ordem/estado compartilhado entre testes",
    "aleatoriedade": "aleatoriedade sem seed fixa",
    "inconclusivo": "inconclusivo — sem sinal claro nas mensagens",
}


def causa_provavel(falhas, dur_passou, dur_falhou):
    """Conta sinais nas mensagens de erro + correlação com duração."""
    contagem = Counter()
    for erro in falhas:
        texto = erro.lower()
        for causa, palavras in _SINAIS:
            if any(p in texto for p in palavras):
                contagem[causa] += 1
    # Falha que demora muito mais que o passe cheira a espera/timeout.
    if dur_passou and dur_falhou and dur_falhou >= 2 * dur_passou:
        contagem["tempo"] += 1
    if not contagem:
        return {"causa": "inconclusivo", "rotulo": _ROTULO_CAUSA["inconclusivo"],
                "confianca_pct": 0.0, "sinais": {}}
    causa, votos = contagem.most_common(1)[0]
    total = sum(contagem.values())
    return {"causa": causa, "rotulo": _ROTULO_CAUSA[causa],
            "confianca_pct": round(100 * votos / total, 1),
            "sinais": dict(sorted(contagem.items()))}


# ------------------------------------------------------------------ análise

def _media(valores):
    return round(sum(valores) / len(valores), 1) if valores else 0.0


def analisar_teste(teste, execucoes):
    # Ordem cronológica: 'quando' se houver, senão a ordem de chegada.
    ordenadas = sorted(enumerate(execucoes),
                       key=lambda p: (p[1]["quando"] or "", p[0]))
    seq = [e for _, e in ordenadas]
    contagem = Counter(e["resultado"] for e in seq)
    # 'erro' conta como falha para fins de instabilidade.
    binario = ["passou" if e["resultado"] == "passou" else "falhou"
               for e in seq if e["resultado"] != "pulado"]
    n = len(binario)
    passou = binario.count("passou")
    falhou = n - passou
    viradas = sum(1 for a, b in zip(binario, binario[1:]) if a != b)
    taxa_flakiness = round(viradas / (n - 1), 4) if n > 1 else 0.0
    taxa_falha = round(falhou / n, 4) if n else 0.0

    if n == 0:
        classificacao, acao = "sem dados", "coletar histórico"
    elif falhou == 0:
        classificacao, acao = "estável", "domado — nenhuma ação"
    elif passou == 0:
        classificacao, acao = "quebrado", "corrigir de verdade (não é flaky)"
    elif viradas >= 3 or taxa_flakiness >= 0.3:
        classificacao, acao = "instável", "quarentena sugerida"
    else:
        classificacao, acao = "instável", "vigiar de perto"

    # Risco: só teste que alterna é risco de flakiness; quebrado é outro problema.
    if classificacao == "instável":
        risco = round(100 * (0.65 * taxa_flakiness + 0.35 * taxa_falha))
    elif classificacao == "quebrado":
        risco = 100
    else:
        risco = 0

    metade = n // 2
    tendencia = "estável"
    if metade >= 2:
        antes = binario[:metade].count("falhou") / metade
        depois = binario[metade:].count("falhou") / (n - metade)
        if depois - antes >= 0.25:
            tendencia = "piorando"
        elif antes - depois >= 0.25:
            tendencia = "melhorando"

    dur_passou = _media([e["duracao_ms"] for e in seq
                         if e["resultado"] == "passou" and e["duracao_ms"]])
    dur_falhou = _media([e["duracao_ms"] for e in seq
                         if e["resultado"] in ("falhou", "erro") and e["duracao_ms"]])
    causa = causa_provavel([e["erro"] for e in seq if e["erro"]],
                           dur_passou, dur_falhou) if falhou else {
        "causa": "—", "rotulo": "sem falhas registradas",
        "confianca_pct": 0.0, "sinais": {}}

    return {
        "teste": teste,
        "execucoes": len(seq),
        "passou": passou, "falhou": falhou,
        "erros": contagem.get("erro", 0), "pulados": contagem.get("pulado", 0),
        "viradas": viradas,
        "taxa_flakiness": taxa_flakiness,
        "taxa_falha": taxa_falha,
        "classificacao": classificacao,
        "acao": acao,
        "quarentena": acao == "quarentena sugerida",
        "risco": risco,
        "tendencia": tendencia,
        "causa_provavel": causa,
        "duracao_media_passou_ms": dur_passou,
        "duracao_media_falhou_ms": dur_falhou,
        "ultimo_resultado": binario[-1] if binario else "pulado",
        "pegadas": "".join("✓" if r == "passou" else "✗" for r in binario),
    }


def analisar(dados):
    execucoes = extrair_execucoes(dados)
    por_teste = defaultdict(list)
    for e in execucoes:
        por_teste[e["teste"]].append(e)
    testes = [analisar_teste(nome, lista) for nome, lista in por_teste.items()]
    # Mais perigosos primeiro: instáveis por risco, depois quebrados, depois estáveis.
    ordem_classe = {"instável": 0, "quebrado": 1, "sem dados": 2, "estável": 3}
    testes.sort(key=lambda t: (ordem_classe[t["classificacao"]], -t["risco"],
                               t["teste"]))
    quarentena = [t["teste"] for t in testes if t["quarentena"]]
    instaveis = [t for t in testes if t["classificacao"] == "instável"]
    quebrados = [t for t in testes if t["classificacao"] == "quebrado"]
    total_exec = sum(t["passou"] + t["falhou"] for t in testes)
    total_falhas = sum(t["falhou"] for t in testes)
    if quarentena:
        veredito = f"{len(quarentena)} teste(s) na rede: quarentena já"
    elif instaveis:
        veredito = "pegadas frescas: instáveis sob vigilância"
    elif quebrados:
        veredito = "sem flaky — o que falha, falha sempre (corrigir)"
    else:
        veredito = "clareira tranquila: nenhum teste instável"
    return {
        "agente": "ara750",
        "total_testes": len(testes),
        "total_execucoes": total_exec,
        "taxa_falha_geral": round(total_falhas / total_exec, 4) if total_exec else 0.0,
        "instaveis": len(instaveis),
        "quebrados": len(quebrados),
        "quarentena": quarentena,
        "veredito": veredito,
        "testes": testes,
    }


def analisar_texto(texto):
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON inválido: {e}") from e
    return analisar(dados)


def relatorio_demo():
    return analisar(dados_demo())


def resumo_texto(rel):
    linhas = [
        f"Caçada: {rel['total_testes']} teste(s), {rel['total_execucoes']} execuções · "
        f"falha geral {rel['taxa_falha_geral'] * 100:.1f}% · "
        f"{rel['instaveis']} instável(is), {rel['quebrados']} quebrado(s)",
        f"Veredito: {rel['veredito']}",
    ]
    for t in rel["testes"]:
        linhas.append(
            f"  {t['pegadas']:<12} {t['teste']}: {t['classificacao']} · "
            f"flakiness {t['taxa_flakiness'] * 100:.0f}% "
            f"({t['viradas']} viradas em {t['passou'] + t['falhou']}) · "
            f"falha {t['taxa_falha'] * 100:.0f}% · risco {t['risco']}")
        if t["classificacao"] in ("instável", "quebrado"):
            c = t["causa_provavel"]
            linhas.append(
                f"      causa provável: {c['rotulo']} "
                f"(confiança {c['confianca_pct']:.0f}%) · tendência {t['tendencia']} · "
                f"ação: {t['acao']}")
    if rel["quarentena"]:
        linhas.append("Quarentena sugerida: " + ", ".join(rel["quarentena"]))
    return "\n".join(linhas) + "\n"


# ------------------------------------------------------------------ gráfico

def _esc(texto):
    return (str(texto).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def grafico_svg(rel=None):
    """Rede de caça em SVG: um aro por teste, malha = flakiness, pegadas embaixo."""
    rel = rel or relatorio_demo()
    testes = rel["testes"]
    largura = 960
    altura = 150 + len(testes) * 86
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}">',
        f'<rect width="{largura}" height="{altura}" fill="#e9e4cf"/>',
        '<text x="36" y="52" font-family="Georgia,serif" font-size="30" '
        'fill="#3d3423">ARA 750 · Py Flaky Hunter</text>',
        f'<text x="36" y="82" font-family="Georgia,serif" font-size="16" '
        f'fill="#6b5d3f">{_esc(rel["veredito"])} — aro cheio de malha é teste instável</text>',
    ]
    cores = {"instável": "#b3541e", "quebrado": "#8c2f2f",
             "estável": "#4a6b3a", "sem dados": "#8a7f63"}
    for i, t in enumerate(testes):
        y = 120 + i * 86
        cor = cores[t["classificacao"]]
        # cabo da rede
        partes.append(f'<line x1="70" y1="{y + 58}" x2="118" y2="{y + 22}" '
                      'stroke="#7a5a33" stroke-width="7" stroke-linecap="round"/>')
        # aro + malha proporcional à flakiness
        partes.append(f'<circle cx="150" cy="{y + 14}" r="30" fill="#f4efdb" '
                      f'stroke="{cor}" stroke-width="5"/>')
        linhas_malha = round(t["taxa_flakiness"] * 6)
        for k in range(1, linhas_malha + 1):
            dx = -24 + k * 8
            partes.append(f'<line x1="{150 + dx}" y1="{y - 8}" x2="{150 + dx}" '
                          f'y2="{y + 36}" stroke="{cor}" stroke-width="1.4" opacity="0.65"/>')
            partes.append(f'<line x1="128" y1="{y - 8 + k * 8}" x2="172" '
                          f'y2="{y - 8 + k * 8}" stroke="{cor}" stroke-width="1.4" opacity="0.65"/>')
        if t["quarentena"]:
            partes.append(f'<text x="150" y="{y + 20}" text-anchor="middle" '
                          'font-size="17" fill="#b3541e">🦋</text>')
        partes.append(
            f'<text x="205" y="{y + 6}" font-family="monospace" font-size="17" '
            f'fill="#3d3423">{_esc(t["teste"])}</text>')
        partes.append(
            f'<text x="205" y="{y + 30}" font-family="Georgia,serif" font-size="14" '
            f'fill="#6b5d3f">{t["classificacao"]} · flakiness '
            f'{t["taxa_flakiness"] * 100:.0f}% · {t["viradas"]} viradas · '
            f'{_esc(t["acao"])}</text>')
        # pegadas: ✓ verde / ✗ vermelho, alternando altura como passos
        for j, pegada in enumerate(t["pegadas"]):
            cor_p = "#4a6b3a" if pegada == "✓" else "#b3541e"
            partes.append(
                f'<text x="{640 + j * 26}" y="{y + 16 + (j % 2) * 16}" '
                f'font-family="monospace" font-size="17" fill="{cor_p}">{pegada}</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
