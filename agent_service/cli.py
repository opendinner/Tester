import argparse
import json

from .server import run_server
from .device import AdbDevice
from .exploration import Explorer, accept


def main():
    parser = argparse.ArgumentParser(description="Tester application knowledge platform shell")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)
    serve.add_argument("--database", default="data/agent.db")
    explore = sub.add_parser("explore")
    explore.add_argument("--package", required=True)
    explore.add_argument("--serial")
    explore.add_argument("--adb", default="adb")
    explore.add_argument("--artifacts")
    explore.add_argument("--output")
    explore.add_argument("--steps", type=int, default=12)
    explore.add_argument("--depth", type=int, default=2)
    accepted = sub.add_parser("accept")
    accepted.add_argument("file")
    accepted.add_argument("--ids", nargs="*")
    args = parser.parse_args()
    if args.command == "serve":
        run_server(args.host, args.port, args.database)
    elif args.command == "explore":
        project_dir = args.output or f"projects/{args.package}"
        artifact_dir = args.artifacts or f"{project_dir}/artifacts"
        path = Explorer(AdbDevice(args.serial, args.adb, artifact_dir), args.package, project_dir).run(args.steps, args.depth)
        print(path)
    elif args.command == "accept":
        print(accept(args.file, args.ids))


if __name__ == "__main__":
    main()
