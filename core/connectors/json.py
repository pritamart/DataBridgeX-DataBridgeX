import json
from .base import BaseConnector

class JSONConnector(BaseConnector):
    name = "JSON Files"
    fields = ["url"]

    def test_connection(self):
        path = (self.params.get("url") or "").strip()
        if not path:
            return False, "❌ No file path provided"
        try:
            with open(path, "r", encoding="utf-8") as fh:
                json.load(fh)
            return True, f"✅ JSON file found and valid: {path}"
        except Exception as e:
            return False, f"❌ JSON error: {e}"
