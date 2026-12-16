.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara750 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara750 demo

grafico:
	./bin/ara750 grafico assets/grafico.svg

serve:
	./bin/ara750 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara750 grafico /tmp/ara750-grafico-check.svg
	diff assets/grafico.svg /tmp/ara750-grafico-check.svg
	./bin/ara750 demo > /dev/null
	./bin/ara750 analisar exemplo/historico.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
