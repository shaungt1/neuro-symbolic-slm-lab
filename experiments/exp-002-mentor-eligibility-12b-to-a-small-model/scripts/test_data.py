import tempfile, unittest
from pathlib import Path
from pipeline import *
from manage import validate_pack, release
import audit_run


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Path("build")
        cls.rows = validate_pack(Path("source"), cls.b)

    def test_counts(self):
        self.assertEqual(len(self.rows), 244)
        self.assertEqual(len(getlines(self.b / "checks/verifier.jsonl")), 32)

    def test_scopes(self):
        g = nx.read_graphml(self.b / "graphs/itla/association.graphml")
        self.assertEqual((len(g), g.number_of_edges()), (21, 30))
        r = getlines(Path("source/requests.jsonl"))[1]
        with self.assertRaises(ValueError):
            scope(g, r)

    def test_unrelated_member_excluded(self):
        r = next(r for r in self.rows.values() if r["group"] == "links")
        self.assertTrue(
            all(
                e["leader"] == r["input"]["member"]["member"] and e["event"] != "e9"
                for e in r["input"]["events"]
            )
        )

    def test_combined_claim(self):
        r = self.rows["demo-04"]
        bad = copy.deepcopy(r["gold"])
        bad["evidence"] = [v.replace("event/s1", "event/s2") for v in bad["evidence"]]
        self.assertEqual(verify_reply(r, json.dumps(bad)), "evidence")

    def test_graphml(self):
        g = nx.read_graphml(self.b / "graphs/itla/core.graphml")
        g.remove_edge("itla/event/s1", "itla/company/arc")
        with self.assertRaises(ValueError):
            validate(g)

    def test_review_gate(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                release(
                    self.rows, self.b / "review/worksheet.csv", Path(d) / "out", False
                )

    def test_equivalent_paths(self):
        row = next(r for r in self.rows.values() if r["alternatives"])
        answer = dict(row["gold"], evidence=row["alternatives"][0])
        self.assertEqual(verify_reply(row, json.dumps(answer)), "pass")

    def test_report_fixture(self):
        # Synthetic scores are temporary fixtures, never published metrics.
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            demo = getlines(self.b / "runner/demo.jsonl")
            inputs = [
                dict(
                    id=r["id"],
                    text=json.dumps(r["gold"]),
                    truth=r["gold"]["decision"],
                    pred=r["gold"]["decision"],
                    valid=True,
                    seconds=1,
                    n_input=1,
                    tokens=[1],
                    **{"pass": True},
                )
                for r in demo
            ]
            save(root / "status.json", {"status": "complete"})
            s = digest(Path("prompt.txt").read_text())
            save(root / "manifest.json", {"prompt": s})
            jlines(root / "predictions.jsonl", inputs)
            save(
                root / "report.json",
                dict(
                    dataset=sha(
                        json.dumps(
                            demo, ensure_ascii=False, separators=(",", ":")
                        ).encode()
                    ),
                    split="demo",
                    prompt=s,
                    results=inputs,
                    metrics=dict(accuracy=1, precision=1, recall=1, pair_accuracy=1),
                ),
            )
            audit_run.review(self.b, root, root / "reports", None)
            self.assertTrue((root / "reports/summary.json").exists())
            report = json.loads((root / "report.json").read_text())
            report["dataset"] = sha(
                json.dumps(
                    getlines(Path("seed/demo.jsonl")),
                    ensure_ascii=False,
                    separators=(",", ":"),
                ).encode()
            )
            save(root / "report.json", report)
            audit_run.review(self.b, root, root / "original", None)
            report["dataset"] = "wrong"
            save(root / "report.json", report)
            with self.assertRaises(ValueError):
                audit_run.review(self.b, root, root / "bad", None)


if __name__ == "__main__":
    unittest.main()
