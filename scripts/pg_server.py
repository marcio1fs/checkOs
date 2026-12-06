"""Inicia o PostgreSQL (via pgserver) e mantém o processo ativo.

Uso: python scripts/pg_server.py
Gera o URI e mantém a conexão aberta para o servidor continuar rodando.
"""
import signal
import sys
import time

import pgserver

PG_DIR = "/tmp/checkos-pg"


def main() -> None:
    server = pgserver.get_server(PG_DIR)
    uri = server.get_uri()
    print(f"PG_URI={uri}", flush=True)
    print("POSTGRES_READY", flush=True)

    stop = False

    def _handle(signum, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _handle)
    signal.signal(signal.SIGINT, _handle)

    # Mantém o processo vivo. O servidor do pgserver roda em threads internas.
    while not stop:
        time.sleep(1)
    print("PG_STOPPED", flush=True)


if __name__ == "__main__":
    main()
