"""Real Flask responses and generated PDF content; no campaigns or services run."""
import copy
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "TESTFILES/ATTACKER-V2/web"))
import app as web
from report_exports import export_html, export_pdf


class Exports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        (self.base / "reports").mkdir()
        self.addCleanup(patch.stopall)
        patch.object(web, "BASE_DIR", self.base).start()
        self.client = web.app.test_client()
        self.report = {
            "schema_version": 1,
            "incident": {"id": "MRN-export", "scenario": "full-incident", "status": "complete", "started": "2026-11-01T12:00:00Z", "ended": "2026-11-01T12:01:00Z"},
            "summary": {"hosts": 2, "compromised": 1, "exfiltration": 1, "impact": 0},
            "inventory": {"hosts": [{"ip": "inventory-host", "hostname": '<img src="file:///etc/passwd" onerror="attack()">'}]},
            "compromised_hosts": {"hosts": [{"ip": "compromised-answer", "password": "STRUCTURED_SECRET"}]},
            "phases": [{"id": "03", "name": "Initial Access", "status": "success", "started": "2026-11-01T12:00:01Z", "ended": "2026-11-01T12:00:03Z",
                        "mitre": {"techniques": [{"id": "T1078", "name": "Valid Accounts"}, {"id": "T1110.001", "name": "Password Guessing", "url": "javascript:attack()"}]},
                        "outcomes": {"success": 1, "failure": 1, "skipped": 1},
                        "events": [{"event": "ACCESS_SUCCESS", "outcome": "success", "source": "source-answer", "target": "target-answer", "timestamp": "precise-time", "protocol": "ssh", "message": '<script>attack()</script> password="QUOTED_SECRET with spaces"'},
                                   {"event": "ACCESS_FAILED", "outcome": "failure"}, {"event": "AUTH_SKIPPED", "outcome": "skipped"}]}],
            "evidence": {"staging": {"path": "/tmp/staging-answer"}, "exfiltration": {"bytes": 1234}, "impact": {"successful": False},
                         "api_key": "API_SECRET", "wordlist": {"words": ["WORDLIST_SECRET"]}, "note": "Authorization: Bearer BEARER_SECRET", "other": 'token: "COLON_SECRET"', "uri": "ssh://user:URL_SECRET@host"},
            "warnings": ["Unavailable optional snapshot"]}
        self.write()

    def write(self):
        self.file = self.base / "reports" / (self.report["incident"]["id"] + ".json")
        self.file.write_text(json.dumps(self.report), encoding="utf8")
        self.before = self.file.read_bytes()

    def get(self, suffix):
        return self.client.get("/api/reports/" + self.report["incident"]["id"] + suffix)

    def test_html_default_and_ground_truth(self):
        investigation = self.get("/export/html")
        self.assertEqual(investigation.status_code, 200)
        self.assertEqual(investigation.mimetype, "text/html")
        html = investigation.get_data(as_text=True)
        for expected in ["Investigation View", "Incident overview", "Summary metrics", "Attack timeline", "MITRE ATT", "Affected assets", "Phase-by-phase", "Detection guidance", "Investigation tasks", "Prevention / Mitigation", "Recommendations"]:
            self.assertIn(expected, html)
        for hidden in ["source-answer", "target-answer", "compromised-answer", "ACCESS_SUCCESS", "/tmp/staging-answer", "precise-time"]:
            self.assertNotIn(hidden, html)
        ground = self.get("/export/html?view=ground-truth")
        html = ground.get_data(as_text=True)
        for expected in ["Ground Truth View", "source-answer", "target-answer", "compromised-answer", "ACCESS_SUCCESS", "ACCESS_FAILED", "AUTH_SKIPPED", "/tmp/staging-answer", "precise-time", "Technical evidence / ground-truth appendix"]:
            self.assertIn(expected, html)
        for url in ["https://attack.mitre.org/techniques/T1078/", "https://attack.mitre.org/techniques/T1110/001/"]:
            self.assertIn('href="' + url + '"', html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("&lt;img", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img ", html)
        self.assertNotIn("javascript:", html)
        self.assertIn("Password Guessing", html)
        self.assertIn("attachment;", ground.headers["Content-Disposition"])
        self.assertEqual(ground.headers["Cache-Control"], "no-store")
        self.assertIn("default-src 'none'", ground.headers["Content-Security-Policy"])
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_pdf_content_links_redaction_and_pagination(self):
        response = self.get("/export/pdf?view=ground-truth")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")
        self.assertTrue(response.data.startswith(b"%PDF-"))
        reader = PdfReader(BytesIO(response.data))
        content = "\n".join(page.extract_text() for page in reader.pages)
        self.assertGreater(len(reader.pages), 1)
        for expected in ["MRN-export", "Full Incident", "Ground Truth View", "Recommendations", "source-answer", "ACCESS_FAILED", "AUTH_SKIPPED", "Page 1"]:
            self.assertIn(expected, content)
        for secret in ["STRUCTURED_SECRET", "API_SECRET", "WORDLIST_SECRET", "QUOTED_SECRET", "COLON_SECRET", "BEARER_SECRET", "URL_SECRET"]:
            self.assertNotIn(secret, content)
            self.assertNotIn(secret, self.get("/export/html?view=ground-truth").get_data(as_text=True))
        uris = [a.get_object().get("/A", {}).get("/URI") for p in reader.pages for a in p.get("/Annots", [])]
        self.assertIn("https://attack.mitre.org/techniques/T1110/001/", uris)
        default = PdfReader(BytesIO(self.get("/export/pdf").data))
        default_text = "\n".join(p.extract_text() for p in default.pages)
        self.assertIn("Investigation View", default_text)
        self.assertNotIn("source-answer", default_text)
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_standalone_same_routes(self):
        self.report.update(report_type="standalone_phase", phase_id="03")
        self.report["incident"]["id"] = "MRN-phase"
        self.write()
        self.assertIn("Standalone phase 03", self.get("/export/html").get_data(as_text=True))
        pdf = PdfReader(BytesIO(self.get("/export/pdf").data))
        self.assertIn("Standalone phase 03", "\n".join(p.extract_text() for p in pdf.pages))

    def test_p12_investigation_pdf_lists_manual_wazuh_evidence(self):
        with patch.object(web, "SCRIPT_DIR", ROOT / "TESTFILES/ATTACKER-V2/scripts"):
            run = self.client.post("/api/techniques/fim", headers={"Origin": "http://localhost"},
                                   json={"action": "create", "path": "lesson/export-fixture.txt"})
        self.assertEqual(run.status_code, 200)
        response = self.client.get(f"/api/reports/MRN-P12-{run.json['run_id']}/export/pdf")
        self.assertEqual(response.status_code, 200)
        reader = PdfReader(BytesIO(response.data))
        content = " ".join(" ".join(page.extract_text().split()) for page in reader.pages)
        for expected in ["Find in Wazuh", "Wazuh agent name or ID", "alert timestamp",
                         "rule ID and description", "full file path", "event type", "SHA-256 values"]:
            self.assertIn(expected, content)
        self.assertNotIn("export-fixture.txt", content)

    def test_historical_minimal_raw_and_immutability(self):
        self.report = {"schema_version": 1, "incident": {"id": "H3-historical"}, "phases": []}
        self.write()
        for format in ("html", "pdf"):
            self.assertEqual(self.get("/export/" + format).status_code, 200)
        raw = self.get("?raw=1").json
        self.assertEqual(raw, self.report)
        self.assertNotIn("analysis_version", raw)
        self.assertEqual(self.file.read_bytes(), self.before)
        self.assertEqual(len(list((self.base / "reports").glob("H3-historical*"))), 1)

    def test_historical_discovery_warnings_match_gui_and_exports(self):
        relevant = ["Unavailable networks: missing network snapshot",
                    "Unavailable inventory: invalid inventory snapshot",
                    "Missing/unreadable ground truth: missing log"]
        unrelated = ["Unavailable web_targets: missing web snapshot", "Unavailable staging: missing staging snapshot"]
        self.report = {
            "schema_version": 1,
            "report_type": "standalone_phase",
            "phase_id": "01",
            "incident": {"id": "MRN-discovery", "status": "complete"},
            "phases": [{"id": "01", "status": "success"}, {"id": "02", "status": "not_run"},
                       {"id": "05", "status": "skipped"}],
            "warnings": relevant + unrelated,
            "evidence_availability": {"networks": "network detail", "staging": "skipped staging detail"},
        }
        self.write()
        response = self.get("")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["warnings"], relevant)
        self.assertEqual(response.json["evidence_availability"], {"networks": "network detail"})
        self.assertEqual(self.get("?raw=1").json, self.report)
        for view in ("investigation", "ground-truth"):
            for format in ("html", "pdf"):
                with self.subTest(view=view, format=format):
                    response = self.get(f"/export/{format}?view={view}")
                    self.assertEqual(response.status_code, 200)
                    if format == "pdf":
                        reader = PdfReader(BytesIO(response.data))
                        content = " ".join(page.extract_text() for page in reader.pages)
                    else:
                        content = response.get_data(as_text=True)
                    content = " ".join(content.split())
                    for message in relevant + ["network detail"]:
                        self.assertIn(message, content)
                    for message in unrelated + ["skipped staging detail"]:
                        self.assertNotIn(message, content)
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_p02_reports_observed_endpoints_and_ground_truth_response(self):
        events = [
            {"event": "WEB_PORT_OPEN", "target": "192.168.1.20", "fields": {"port": "3010"}},
            {"event": "WEB_TARGET", "target": "192.168.1.20",
             "fields": {"port": "3010", "protocol": "http", "http_code": "200"}},
            {"event": "WEB_SERVICE_REJECTED", "target": "192.168.1.20", "fields": {"port": "8080"}},
        ]
        self.report = {
            "schema_version": 1,
            "report_type": "standalone_phase",
            "phase_id": "02",
            "incident": {"id": "MRN-web", "status": "complete"},
            "phases": [{"id": "02", "name": "Web Discovery", "status": "success", "events": events}],
            "evidence": {"web_targets": {
                "incident_id": "MRN-web",
                "configured_ports": [3010, 8080, 8443],
                "targets": [{"ip": "192.168.1.20", "port": 3010, "protocol": "http", "http_code": 200,
                             "title": "OWASP Juice Shop"}],
            }},
        }
        self.write()
        endpoints = self.get("").json["phases"][0]["web_endpoints"]
        self.assertEqual([entry["endpoint"] for entry in endpoints], ["192.168.1.20:3010", "192.168.1.20:8080"])
        self.assertEqual(endpoints[0]["response"], "HTTP 200")
        self.assertEqual(endpoints[0]["title"], "OWASP Juice Shop")
        self.assertEqual(endpoints[1]["response"], "TCP port open, no HTTP(S) response observed")
        for view in ("investigation", "ground-truth"):
            for format in ("html", "pdf"):
                with self.subTest(view=view, format=format):
                    response = self.get(f"/export/{format}?view={view}")
                    self.assertEqual(response.status_code, 200)
                    if format == "pdf":
                        reader = PdfReader(BytesIO(response.data))
                        content = " ".join(page.extract_text() for page in reader.pages)
                    else:
                        content = response.get_data(as_text=True)
                    self.assertIn("192.168.1.20:3010", content)
                    self.assertIn("192.168.1.20:8080", content)
                    self.assertNotIn("192.168.1.20:8443", content)
                    self.assertEqual("OWASP Juice Shop" in content, view == "ground-truth")
                    self.assertEqual("192.168.1.20:3010 | HTTP 200" in " ".join(content.split()),
                                     view == "ground-truth")
        self.assertEqual(self.file.read_bytes(), self.before)
        self.report["evidence"]["web_targets"]["incident_id"] = "MRN-unrelated"
        self.write()
        endpoints = self.get("").json["phases"][0]["web_endpoints"]
        self.assertEqual(endpoints[0]["title"], "")
        self.assertEqual(endpoints[0]["response"], "HTTP 200")

    def test_p01_ground_truth_adds_port_uses_to_recorded_endpoints(self):
        self.report = {
            "schema_version": 1,
            "report_type": "standalone_phase",
            "phase_id": "01",
            "incident": {"id": "MRN-ports", "status": "complete"},
            "phases": [{"id": "01", "name": "Discovery", "status": "success", "events": [
                {"event": "PORT_OBSERVATION", "target": "192.168.3.20", "fields": {"port": "22", "state": "open"}},
                {"event": "PORT_OBSERVATION", "target": "192.168.3.21", "fields": {"port": "8443", "state": "open"}},
            ]}],
            "inventory": {"incident_id": "MRN-ports", "configured_tcp_ports": [22, 502, 1502, 5020, 10001],
                          "hosts": [{"ip": "192.168.3.20", "tcp_ports": {
                              "22": {"port": 22, "state": "open"}, "502": {"port": 502, "state": "filtered"},
                              "1502": {"port": 1502, "state": "open"}, "10001": {"port": 10001, "state": "open"},
                          }}]},
        }
        self.write()
        response = self.get("")
        self.assertEqual(response.status_code, 200)
        ports = response.json["phases"][0]["open_ports"]
        self.assertEqual([(port["ip"], port["port"]) for port in ports], [
            ("192.168.3.20", 22), ("192.168.3.20", 1502), ("192.168.3.20", 10001), ("192.168.3.21", 8443),
        ])
        self.assertEqual(ports[0]["typical_use"], "SSH remote administration")
        self.assertEqual(ports[1]["lab_use"], "Cooling loop (Modbus TCP)")
        self.assertEqual(ports[2]["typical_use"], "Unknown")
        self.assertEqual([port["ot_candidate"] for port in ports], [False, True, False, False])
        for view in ("investigation", "ground-truth"):
            for format in ("html", "pdf"):
                with self.subTest(view=view, format=format):
                    response = self.get(f"/export/{format}?view={view}")
                    self.assertEqual(response.status_code, 200)
                    if format == "pdf":
                        content = " ".join(page.extract_text() for page in PdfReader(BytesIO(response.data)).pages)
                    else:
                        content = response.get_data(as_text=True)
                    content = " ".join(content.split())
                    for endpoint in ("192.168.3.20 | TCP 22", "192.168.3.20 | TCP 1502", "192.168.3.21 | TCP 8443"):
                        self.assertIn(endpoint, content)
                    for hint in ("SSH remote administration", "Cooling loop (Modbus TCP)", "CyberLab role", "OT candidate"):
                        self.assertEqual(hint in content, view == "ground-truth", hint)
                    self.assertNotIn("OpenPLC Editor API", content)
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_p03_endpoints_and_access_results_are_readable_in_reports(self):
        events = [
            {"event": "ACCESS_SUCCESS", "target": "192.168.1.20", "protocol": "ssh",
             "fields": {"port": "22", "password": "FIXTURE_SECRET"}},
            {"event": "ACCESS_FAILED", "target": "192.168.1.21", "protocol": "winrm-http",
             "fields": {"port": "15985"}},
        ]
        self.report = {
            "schema_version": 1,
            "report_type": "standalone_phase",
            "phase_id": "03",
            "incident": {"id": "MRN-access", "status": "complete"},
            "phases": [{"id": "03", "name": "Initial Access", "status": "success", "events": events}],
            "evidence": {"compromised": {"incident_id": "MRN-access", "producer": "P03", "results": [
                {"target": "192.168.1.20", "protocol": "ssh", "port": 22, "authenticated": True},
            ]}},
        }
        self.write()
        response = self.get("")
        self.assertEqual(response.status_code, 200)
        endpoints = response.json["phases"][0]["access_endpoints"]
        self.assertEqual(endpoints, [
            {"ip": "192.168.1.20", "protocol": "SSH", "port": 22, "result": "Authenticated"},
            {"ip": "192.168.1.21", "protocol": "WinRM HTTP", "port": 15985, "result": "Access check failed"},
        ])
        for view in ("investigation", "ground-truth"):
            for format in ("html", "pdf"):
                with self.subTest(view=view, format=format):
                    response = self.get(f"/export/{format}?view={view}")
                    self.assertEqual(response.status_code, 200)
                    if format == "pdf":
                        content = " ".join(page.extract_text() for page in PdfReader(BytesIO(response.data)).pages)
                    else:
                        content = response.get_data(as_text=True)
                    content = " ".join(content.split())
                    self.assertIn("192.168.1.20 | SSH | 22", content)
                    self.assertIn("192.168.1.21 | WinRM HTTP | 15985", content)
                    self.assertEqual("22 | Authenticated" in content, view == "ground-truth")
                    self.assertNotIn("FIXTURE_SECRET", content)
        self.assertEqual(self.file.read_bytes(), self.before)
        self.report["phases"][0]["events"] = []
        self.write()
        phase = self.get("").json["phases"][0]
        self.assertEqual(phase["access_endpoints"], endpoints[:1])
        self.assertIn("1 verified protocol successes", phase["action_outcome"])

    def test_invalid_missing_and_unavailable_dependency(self):
        for suffix in ("/export/html?view=teacher", "/export/txt"):
            self.assertEqual(self.get(suffix).status_code, 400)
        self.assertEqual(self.client.get("/api/reports/MRN-missing/export/html").status_code, 404)
        self.assertEqual(self.client.get("/api/reports/not-valid/export/pdf").status_code, 404)
        with patch.object(web, "export_pdf", side_effect=ImportError("missing")):
            self.assertEqual(self.get("/export/pdf").status_code, 503)
            self.assertEqual(self.get("/export/html").status_code, 200)
        self.file.write_text("not json")
        self.assertEqual(self.get("/export/html").status_code, 404)

    def test_long_evidence_and_host_text_never_interpreted(self):
        self.report["events"] = [{"message": "x" * 18000 + '<img src="https://example.invalid/x">'}]
        pdf = PdfReader(BytesIO(export_pdf(self.report, "ground-truth")))
        self.assertGreater(len(pdf.pages), 2)
        with patch.dict(os.environ, {"NORDIC_SSH_PASSWORD": "ENV_SECRET"}):
            self.report["events"] = [{"message": "ENV_SECRET"}]
            self.assertNotIn("ENV_SECRET", export_html(self.report, "ground-truth"))


if __name__ == "__main__":
    unittest.main()
