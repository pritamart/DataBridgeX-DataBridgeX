from pymongo import MongoClient

class MongoDBConnector:
    def __init__(self, params):
        self.params = params

    def test_connection(self):
        try:
            client = MongoClient(
                host=self.params.get("host"),
                port=int(self.params.get("port", 27017)),
                username=self.params.get("username") or None,
                password=self.params.get("password") or None
            )
            client.list_database_names()
            client.close()
            return True, "MongoDB connection successful"
        except Exception as e:
            return False, str(e)

    def list_tables(self):
        try:
            client = MongoClient(
                host=self.params.get("host"),
                port=int(self.params.get("port", 27017)),
                username=self.params.get("username") or None,
                password=self.params.get("password") or None
            )
            db = client[self.params.get("database", "test")]
            collections = db.list_collection_names()
            client.close()
            return collections
        except Exception:
            return []
