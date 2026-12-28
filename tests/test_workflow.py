"""Run with python -m unittest. No Ollama service required."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
from pypdf import PdfReader
from io import BytesIO
import analytics, app, reasoning
from sample_data import ROOT, SALES, NOTES


class Workspace(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(app, "DB", Path(tmp.name) / "test.sqlite"))
        self.enterContext(
            patch.object(
                reasoning,
                "models",
                return_value={"online": False, "chat": False, "embed": False},
            )
        )
        app.init()
        self.client = TestClient(app.app, headers={"X-IntelliCore": "local"})
        self.account("user1")

    def account(self, name):
        result = self.client.post(
            "/api/session", json=dict(name=name, password="testing-demo", create=True)
        )
        self.assertEqual(result.status_code, 200)

    def demo(self):
        self.assertEqual(self.client.post("/api/demo").json()["added"], 2)
        files = self.state()["files"]
        return next(f["id"] for f in files if f["kind"] == "table")

    def state(self):
        return self.client.get("/api/state").json()

    def test_combined(self):
        fid = self.demo()
        q = "Compare Q1 and Q2 revenue and explain the change"
        aid = self.client.post(
            "/api/ask", json=dict(question=q, table=fid, ai=False)
        ).json()["id"]
        record = self.state()["history"][0]
        self.assertIn("-5.71%", record["answer"])
        self.assertIn("-60,000", record["answer"])
        self.assertEqual(len(record["chart"]["audit"]), 2)
        self.assertEqual(record["references"][0]["page"], 1)
        pdf = self.client.get(f"/api/reports/{aid}")
        text = " ".join(p.extract_text() for p in PdfReader(BytesIO(pdf.content)).pages)
        for value in ["IntelliCore AI", "840,000", "792,000", "Page 1"]:
            self.assertIn(value, text)
        self.client.delete(f"/api/history/{aid}")
        self.assertFalse(self.state()["history"])

    def test_isolation(self):
        fid = self.demo()
        aid = self.client.post(
            "/api/ask", json=dict(question="Revenue by quarter", table=fid)
        ).json()["id"]
        self.client.delete("/api/session")
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.account("user2")
        self.assertFalse(self.state()["files"])
        self.assertEqual(self.client.get(f"/api/reports/{aid}").status_code, 404)
        self.assertEqual(
            self.client.get(f"/api/chart/{fid}?measure=Revenue").status_code, 404
        )
        self.client.delete(f"/api/files/{fid}")
        self.client.post(
            "/api/session", json=dict(name="user1", password="testing-demo")
        )
        self.assertEqual(len(self.state()["files"]), 2)

    def test_files(self):
        for name in [SALES, NOTES, "Sales workbook.xlsx"]:
            res = self.client.post(
                "/api/files", files={"file": (name, (ROOT / name).read_bytes())}
            )
            self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self.state()["files"]), 3)
        for t in self.state()["files"]:
            if t["kind"] == "table":
                chart = self.client.get(
                    "/api/chart/" + str(t["id"]) + "?measure=Revenue&group=Quarter"
                ).json()
                self.assertEqual(
                    [v["value"] for v in chart["points"]], [840000, 792000]
                )

    def test_no_match(self):
        self.demo()
        self.client.post(
            "/api/ask",
            json=dict(question="What dental insurance is offered?", mode="docs"),
        )
        self.assertFalse(self.state()["history"][0]["references"])

    def test_bad_headers(self):
        with self.assertRaises(ValueError):
            analytics.parse_table("invalid.csv", b"A,A\n2,3")

    def test_local_boundaries(self):
        self.assertEqual(TestClient(app.app).post("/api/demo").status_code, 403)
        self.assertEqual(
            self.client.post(
                "/api/demo", headers={"Sec-Fetch-Site": "cross-site"}
            ).status_code,
            403,
        )

    def test_plan_validation(self):
        fid = self.demo()
        for q in [
            "Total revenue for Q4",
            "Revenue by color",
            "Median revenue",
            "Revenue and cost by quarter",
        ]:
            self.assertEqual(
                self.client.post(
                    "/api/ask", json=dict(question=q, table=fid, mode="data")
                ).status_code,
                422,
            )

    def test_parameter_binding(self):
        t = analytics.parse_table("books.csv", b"Author,Units\nO'Brien,23\nHall,6")
        chart = analytics.run(t, analytics.plan(t, "total units for O'Brien"))
        self.assertEqual(chart["params"], ["O'Brien"])
        self.assertNotIn("O'Brien", chart["sql"])
        self.assertEqual(chart["points"][0]["value"], 23)

    def test_missing_values(self):
        t = analytics.parse_table("test.csv", b"Region,Cost\nEast,100\nEast,\nSouth,25")
        self.assertEqual(
            analytics.run(t, analytics.plan(t, "average cost"))["points"][0]["value"],
            62.5,
        )
        self.assertEqual(
            analytics.run(t, analytics.plan(t, "row count"))["points"][0]["value"], 3
        )
