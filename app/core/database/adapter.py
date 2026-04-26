import sqlite3 as sqlite
import mariadb as mariadb
from abc import ABC, abstractmethod

type Connection = sqlite.Connection | mariadb.Connection
type Cursor = sqlite.Cursor | mariadb.Cursor

class WrapCursor:

    def __init__(self, connection: Connection, **kwargs):
        self.connection = connection
        self.cursor: Cursor = connection.cursor(**kwargs)

    def __enter__(self) -> Cursor:
        return self.cursor

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.connection.commit()
        self.cursor.close()
        self.connection.close()

class Adapter(ABC):

    def __init__(self):
        pass

    @abstractmethod
    def check_configuration(self, configuration: dict):
        pass

    @abstractmethod
    def connect(self, configuration: dict) -> Connection:
        pass