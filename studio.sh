#!/usr/bin/env bash
# Entry point: ./studio.sh <command> <production>
cd "$(dirname "$0")" && exec .venv/bin/python -m studio.cli "$@"
