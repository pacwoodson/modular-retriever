from contextlib import contextmanager
import psycopg2

class PGConnector:
    def __init__(self, host = 'localhost', port = '5432', database = 'postgres', user = 'postgres', password = 'postgres'):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password

    
    def get_database_connection(self):
        """Create and return a database connection"""
        try:
            connection = psycopg2.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                port=self.port
            )
            return connection
        except psycopg2.Error as e:
            print(f"Error connecting to PostgreSQL: {e}")
            raise

    
    @contextmanager
    def get_cursor(self):
        """Get a database cursor using context manager"""
        connection = self.get_database_connection()
        cursor = None
        try:
            cursor = connection.cursor()
            yield cursor, connection
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    @staticmethod
    def parse_cursor_row(row, cursor):
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))