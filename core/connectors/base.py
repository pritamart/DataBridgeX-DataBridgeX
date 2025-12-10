class BaseConnector:
    name = "Base"
    fields = []

    def __init__(self, params):
        self.params = params or {}

    def test_connection(self):
        raise NotImplementedError("Implement in subclass")
