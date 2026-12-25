import argparse
import json

from .server import run_server


def main():
    parser = argparse.ArgumentParser(description="Tester application knowledge platform shell")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)
    serve.add_argument("--database", default="data/agent.db")
    args = parser.parse_args()
    if args.command == "serve":
        run_server(args.host, args.port, args.database)


if __name__ == "__main__":
    main()
