"""Offline tool checks. Skill decisions are scored separately using cases.md."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agent_service.handoff import run_dir, validate, publish, query


class HandoffTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.identity = ("tester", "org.example.app", "run01")
        self.directory = self.root / "projects/org.example.app/runs/run01"
        self.directory.mkdir(parents=True)
        (self.directory / "start.xml").write_text("<hierarchy/>")
        self.data = dict(project_id="tester", package_name="org.example.app",
                         run_id="run01", app_version="1", stop_reason="budget",
                         pending=[dict(feature_id="online", goal="load", requires=["network"],
                                       evidence=["start.xml"]),
                                  dict(feature_id="local", goal="inspect", requires=[],
                                       evidence=["start.xml"])],
                         review=[dict(finding="limited sample", next_check="repeat",
                                      evidence=["start.xml"])])

    def test_resume_keeps_blocked_work(self):
        directory = run_dir(self.root, *self.identity)
        publish(directory, validate(self.data, directory, *self.identity))
        saved = json.loads((directory / "handoff.json").read_text(encoding="utf-8"))
        offline = query(saved, [])
        self.assertEqual([r["feature_id"] for r in offline["ready"]], ["local"])
        self.assertEqual(offline["blocked"][0]["missing"], ["network"])
        self.assertEqual(query(saved, ["network"])["ready"], self.data["pending"])
        self.assertEqual(saved, self.data)

    def test_cannot_overwrite(self):
        publish(self.directory, self.data)
        with self.assertRaises(FileExistsError):
            publish(self.directory, {"pending": []})
        self.assertEqual(json.loads((self.directory / "handoff.json").read_text()), self.data)

    def test_run_scope(self):
        for identity in (("other", "org.example.app", "run01"),
                         ("tester", "../org.example.app", "run01"),
                         ("tester", "org.example.app", "../run01")):
            with self.assertRaises(ValueError):
                run_dir(self.root, *identity)
        for field in ("package_name", "run_id", "project_id"):
            with self.assertRaises(ValueError):
                validate({**self.data, field: "other"}, self.directory, *self.identity)

    def test_requires_local_evidence(self):
        (self.directory.parent / "outside.xml").touch()
        for ref in ([], ["missing.xml"], ["../outside.xml"], ["/abs.xml"], ["C:/outside.xml"]):
            self.data["review"][0]["evidence"] = ref
            with self.assertRaises(ValueError):
                validate(self.data, self.directory, *self.identity)

    def test_no_formal_decisions(self):
        self.data["pending"][0]["status"] = "confirmed"
        with self.assertRaises(ValueError):
            validate(self.data, self.directory, *self.identity)
