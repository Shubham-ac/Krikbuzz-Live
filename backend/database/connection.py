import os
import mysql.connector
from config import Config


def get_db_connection():
    try:
        ca_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "tidb-ca.pem"
        )

        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            port=Config.DB_PORT,
            ssl_ca=ca_path,
            ssl_verify_cert=True,
            ssl_verify_identity=True
        )
        return connection

    except mysql.connector.Error as error:
        print("Database Connection Error:", error)
        return None