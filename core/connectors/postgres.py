import psycopg2

class PostgresConnector:
    def __init__(self, params):
        self.params = params

    def test_connection(self):
        try:
            conn = psycopg2.connect(
                host=self.params.get("host"),
                port=int(self.params.get("port", 5432)),
                user=self.params.get("username"),
                password=self.params.get("password"),
                dbname=self.params.get("database", "")
            )
            conn.close()
            return True, "Postgres connection successful"
        except Exception as e:
            return False, str(e)

    def list_tables(self):
        try:
            conn = psycopg2.connect(
                host=self.params.get("host"),
                port=int(self.params.get("port", 5432)),
                user=self.params.get("username"),
                password=self.params.get("password"),
                dbname=self.params.get("database", "")
            )
            cursor = conn.cursor()
            cursor.execute("""
                SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';
            """)
            tables = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return tables
        except Exception:
            return []

    def fetch_table(self, table_name):
        conn = psycopg2.connect(
            host=self.params.get("host"),
            port=int(self.params.get("port", 5432)),
            user=self.params.get("username"),
            password=self.params.get("password"),
            dbname=self.params.get("database", "")
        )
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM {table_name}")
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        cursor.close()
        conn.close()
        return cols, rows

    def create_table_and_insert(self, table_name, cols, rows):
        conn = psycopg2.connect(
            host=self.params.get("host"),
            port=int(self.params.get("port", 5432)),
            user=self.params.get("username"),
            password=self.params.get("password"),
            dbname=self.params.get("database", "")
        )
        cursor = conn.cursor()
        col_defs = ", ".join([f"{c} TEXT" for c in cols])
        cursor.execute(f'CREATE TABLE IF NOT EXISTS "{table_name}" ({col_defs})')
        placeholders = ", ".join(["%s"] * len(cols))
        cursor.executemany(
            f'INSERT INTO "{table_name}" VALUES ({placeholders})', rows
        )
        conn.commit()
        cursor.close()
        conn.close()
