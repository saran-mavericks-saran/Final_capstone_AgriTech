import configparser
import os


class PropertyReader:
    @staticmethod
    def _load_config(config_path: str = "config.ini") -> configparser.ConfigParser:
        if not os.path.exists(config_path):
            # Look one directory up if running from inside tests/ or main/
            parent_path = os.path.join("..", config_path)
            if os.path.exists(parent_path):
                config_path = parent_path
            else:
                raise FileNotFoundError(f"Configuration file '{config_path}' not found.")
        config = configparser.ConfigParser()
        config.read(config_path)
        return config

    @staticmethod
    def get_sql_connection_string(config_path: str = "config.ini") -> str:
        config = PropertyReader._load_config(config_path)
        sql_cfg = config["sqlserver"]
        driver = sql_cfg.get("driver", "ODBC Driver 17 for SQL Server")
        server = sql_cfg.get("server", "localhost\\SQLEXPRESS")
        database = sql_cfg.get("database", "AgriTechDB")
        username = sql_cfg.get("username", "").strip()
        password = sql_cfg.get("password", "").strip()

        if username and password:
            return (
                f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
                f"UID={username};PWD={password};TrustServerCertificate=yes;"
            )
        return (
            f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
            f"Trusted_Connection=yes;TrustServerCertificate=yes;"
        )

    @staticmethod
    def get_mongo_settings(config_path: str = "config.ini") -> tuple[str, str]:
        config = PropertyReader._load_config(config_path)
        mongo_cfg = config["mongodb"]
        uri = mongo_cfg.get("uri", "mongodb://localhost:27017/")
        db_name = mongo_cfg.get("database", "agritech_logs")
        return uri, db_name