"""Validate and publish a write-once, run-local handoff. No device I/O."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run_dir(root, project_id, package, run_id):
    check(project_id == "tester", "unexpected project")
    check(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", package),
          "invalid package name")
    check(re.fullmatch(r"[A-Za-z0-9_-]+", run_id), "invalid run ID")
    path = Path(root).resolve()
    for name in ("projects", package, "runs", run_id):
        path = path / name
        check(path.is_dir() and path.resolve() == path, "missing or redirected run directory")
    return path


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(data, directory, project_id, package, run_id):
    check(isinstance(data, dict), "expected a JSON object")
    check(set(data) == {"project_id", "package_name", "run_id", "app_version",
                        "stop_reason", "pending", "review"}, "unexpected or missing fields")
    check((data["project_id"], data["package_name"], data["run_id"]) ==
          (project_id, package, run_id), "run identity mismatch")
    check(text(data["app_version"]) and text(data["stop_reason"]), "missing version or stop reason")
    for group in ("pending", "review"):
        check(isinstance(data[group], list), "expected array for " + group)
        for row in data[group]:
            fields = ("feature_id", "goal") if group == "pending" else ("finding", "next_check")
            keys = {*fields, "evidence"}
            if group == "pending":
                keys.add("requires")
            check(isinstance(row, dict) and set(row) == keys and all(text(row[k]) for k in fields),
                  "invalid " + group + " item")
            if group == "pending":
                check(isinstance(row["requires"], list) and all(map(text, row["requires"])),
                      "invalid prerequisites")
            refs = row["evidence"]
            check(isinstance(refs, list) and refs, "missing evidence")
            for ref in refs:
                check(text(ref) and not any(c in ref for c in (":", "\\", "\0"))
                      and not ref.startswith("/") and ".." not in ref.split("/"),
                      "invalid evidence path")
                path = (directory / ref).resolve()
                check(path.is_relative_to(directory) and path.name.lower() != "handoff.json"
                      and path.is_file(), "missing or external evidence: " + ref)
    return data


def publish(directory, data):
    # A hard link makes the completed file visible without replacing an earlier handoff.
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        staging.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.link(staging, directory / "handoff.json")
    finally:
        staging.unlink(missing_ok=True)


def query(data, available):
    ready, blocked = [], []
    for row in data["pending"]:
        missing = sorted(set(row["requires"]) - set(available))
        if missing:
            blocked.append({**row, "missing": missing})
        else:
            ready.append(row)
    return {**{k: v for k, v in data.items() if k != "pending"},
            "ready": ready, "blocked": blocked}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="action")
    for action in ("save", "show"):
        cmd = commands.add_parser(action)
        cmd.add_argument("--project-id", required=True)
        cmd.add_argument("--package", required=True)
        cmd.add_argument("--run", required=True)
        if action == "save":
            cmd.add_argument("--input", type=Path, required=True)
        else:
            cmd.add_argument("--available", action="append", default=[])
    args = parser.parse_args()
    try:
        identity = args.project_id, args.package, args.run
        directory = run_dir(".", *identity)
        path = directory / "handoff.json"
        if args.action == "save":
            source = args.input
        else:
            check(path.resolve() == path, "redirected handoff")
            source = path
        data = validate(json.loads(source.read_text(encoding="utf-8-sig")), directory, *identity)
        if args.action == "save":
            publish(directory, data)
            print(path)
        else:
            print(json.dumps(query(data, args.available), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
