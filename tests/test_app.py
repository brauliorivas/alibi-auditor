import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from alibi_auditor import archive, auditor, config, docket, server, views


class DocketTests(unittest.TestCase):
    def test_database_reopens_and_cases_stay_with_their_browser(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(config, "DATABASE", Path(folder) / "cases.db"):
            docket.initialize()
            case = dict(id="A-test", excuse="<test>")
            docket.save("browser-a", case)
            docket.initialize()
            self.assertEqual(docket.lookup("browser-a", case["id"]), case)
            self.assertIsNone(docket.lookup("browser-b", case["id"]))
            self.assertEqual(docket.history("browser-b"), [docket.SAMPLE])
            self.assertIn(b"&lt;test&gt;", views.intake(docket.history("browser-a")))

    def test_source_download_includes_project_files_only(self):
        with zipfile.ZipFile(io.BytesIO(server.source_zip())) as bundle:
            names = {str(Path(name).relative_to("alibi-auditor")) for name in bundle.namelist()}
            self.assertEqual(names, set(server.SOURCE_FILES))
            self.assertTrue({"uv.lock", "pyproject.toml", "alibi_auditor/templates/base.html"} <= names)
            self.assertTrue(names.isdisjoint({"box-id", ".env", "cases.sqlite3", "demo.mp4"}))

    def test_unknown_evidence_id_rejected(self):
        raw = json.dumps(dict(match="unknown", observation="A goose.", verdict="Filed."))
        with self.assertRaises(auditor.AuditError):
            auditor.parse_report(raw, [docket.SAMPLE])

    def test_box_failure_is_reported(self):
        with patch.dict("os.environ", BOX_CONNECTION_ID="sample"), patch.object(archive, "upload", side_effect=OSError):
            self.assertIn("unsuccessful", archive.file_case({"id":"A-test"}))
