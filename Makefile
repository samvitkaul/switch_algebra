MICROMAMBA ?= micromamba
ENV ?= sadev
MAMBA_CACHE ?= /tmp/sadev-mamba-cache
RUN = XDG_CACHE_HOME=$(MAMBA_CACHE) $(MICROMAMBA) run -n $(ENV)

.PHONY: test check paper

test:
	$(RUN) pytest -q

check:
	$(RUN) ruff check .
	$(RUN) pyright src
	$(RUN) coverage run -m pytest -q
	$(RUN) coverage report

paper:
	latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=docs/paper docs/paper/essence.tex
