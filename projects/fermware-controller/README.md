# FermWare Controller

AI-supervised fermentation control with 21 CFR Part 11 compliance.

This repository is the controller/runtime layer (FastAPI + OPC-UA integration + simulation).

## Development

Option A (recommended): use the Makefile.

```bash
python3 -m venv .venv
source .venv/bin/activate
make dev
make test
```

Option B: run the commands directly.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e ".[dev]"
pytest
```

## CLI

```bash
fermware --help
fermware-sim --help
```
