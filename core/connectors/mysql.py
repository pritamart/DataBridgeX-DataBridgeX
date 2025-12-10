import mysql.connector

class MySQLConnector:
    def __init__(self, params):
        self.params = params

    def test_connection(self):
        try:
            conn = mysql.connector.connect(
                host=self.params.get("host"),
                port=int(self.params.get("port", 3306)),
                user=self.params.get("username"),
                password=self.params.get("password"),
                database=self.params.get("database", "")
            )
            conn.close()
            return True, "MySQL connection successful"
        except Exception as e:
            return False, str(e)

    def list_tables(self):
        try:
            conn = mysql.connector.connect(
                host=self.params.get("host"),
                port=int(self.params.get("port", 3306)),
                user=self.params.get("username"),
                password=self.params.get("password"),
                database=self.params.get("database", "")
            )
            cursor = conn.cursor()
            cursor.execute("SHOW TABLES;")
            tables = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return tables
        except Exception:
            return []

    def fetch_table(self, table_name):
        """Return all rows + columns from a table"""
        conn = mysql.connector.connect(
            host=self.params.get("host"),
            port=int(self.params.get("port", 3306)),
            user=self.params.get("username"),
            password=self.params.get("password"),
            database=self.params.get("database", "")
        )
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM {table_name}")
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        cursor.close()
        conn.close()
        return cols, rows

    def create_table_and_insert(self, table_name, cols, rows):
        """Create table + insert data"""
        conn = mysql.connector.connect(
            host=self.params.get("host"),
            port=int(self.params.get("port", 3306)),
            user=self.params.get("username"),
            password=self.params.get("password"),
            database=self.params.get("database", "")
        )
        cursor = conn.cursor()
        col_defs = ", ".join([f"{c} TEXT" for c in cols])
        cursor.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({col_defs})")
        placeholders = ", ".join(["%s"] * len(cols))
        cursor.executemany(
            f"INSERT INTO {table_name} VALUES ({placeholders})", rows
        )
        conn.commit()
        cursor.close()
        conn.close()
