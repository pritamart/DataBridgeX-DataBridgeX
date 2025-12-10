class MongoDBConnector(BaseConnector):
    name = "MongoDB"
    fields = ["host", "port", "database", "username", "password"]

    def test_connection(self):
        try:
            conn = MongoClient(
                host=self.params.get("host", "127.0.0.1"),
                port=int(self.params.get("port", 27017)),
                username=self.params.get("username"),
                password=self.params.get("password"),
                connectTimeoutMS=5000
            )
            # Test by accessing the database
            db = conn[self.params.get("database")]
            db.command("ping")
            conn.close()
            return True, "✅ MongoDB connection successful!"
        except Exception as e:
            return False, f"❌ MongoDB error: {e}"