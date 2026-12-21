import pyodbc
from pymongo import MongoClient
from util.property_reader import PropertyReader


class DBConnection:
    _sql_conn = None
    _mongo_client = None

    @staticmethod
    def get_connection(config_path: str = "config.ini"):
        if DBConnection._sql_conn is None:
            conn_str = PropertyReader.get_sql_connection_string(config_path)
            DBConnection._sql_conn = pyodbc.connect(conn_str)
        return DBConnection._sql_conn

    @staticmethod
    def get_mongo_database(config_path: str = "config.ini"):
        uri, db_name = PropertyReader.get_mongo_settings(config_path)
        if DBConnection._mongo_client is None:
            DBConnection._mongo_client = MongoClient(uri, serverSelectionTimeoutMS=3000)
        return DBConnection._mongo_client[db_name]

    @staticmethod
    def close_connections() -> None:
        if DBConnection._sql_conn is not None:
            DBConnection._sql_conn.close()
            DBConnection._sql_conn = None
        if DBConnection._mongo_client is not None:
            DBConnection._mongo_client.close()
            DBConnection._mongo_client = None