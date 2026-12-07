init:
    uv sync --all-groups
    uv run prek install

check:
    uv run --locked ruff check .
    uv run --locked ruff format --check .
    uv run --locked ty check
    uv run --locked pyrefly check

build:
    uv build

preview:
    uv run --locked zensical serve

test:
    uv run --locked python -m pytest
