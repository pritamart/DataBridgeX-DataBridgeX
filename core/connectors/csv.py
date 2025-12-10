import os
from .base import BaseConnector

class CSVConnector(BaseConnector):
    name = "CSV Files"
    fields = ["url"]

    def test_connection(self):
        path = (self.params.get("url") or "").strip()
        if not path:
            return False, "❌ No file path provided"
        if os.path.exists(path):
            return True, f"✅ File found: {path}"
        return False, f"❌ File not found at {path}"
