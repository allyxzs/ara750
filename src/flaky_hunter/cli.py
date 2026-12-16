"""CLI do ARA 750 — Py Flaky Hunter."""

import json
import sys

from .core import analisar_texto, grafico_svg, relatorio_demo, resumo_texto
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 750 — Py Flaky Hunter (armadilha de caça / rede de borboletas)
Testes instáveis caçados e domados a partir do histórico de execuções.
Nada sai da máquina.

Uso:
  ara750 demo                      caçada determinística de exemplo
  ara750 analisar [historico.json] analisa um histórico (sem arquivo: stdin)
  ara750 analisar --json arq       relatório em JSON (quarentena p/ CI)
  ara750 grafico [arquivo]         gera o SVG das redes (ou stdout)
  ara750 serve                     interface web em http://127.0.0.1:{PORTA}
  ara750 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara750", VERSAO)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "serve":
            servir()
        elif comando == "analisar":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            texto = (open(resto[0], encoding="utf-8").read()
                     if resto and resto[0] != "-" else sys.stdin.read())
            rel = analisar_texto(texto)
            if json_out:
                print(json.dumps(rel, ensure_ascii=False, indent=2))
            else:
                print(resumo_texto(rel), end="")
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, OSError) as e:
        print("erro:", e, file=sys.stderr)
        return 1
    return 0
