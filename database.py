
import os
import pyodbc
from dotenv import load_dotenv

# تحميل بيانات الاتصال
load_dotenv()


# الاتصال بقاعدة البيانات
def get_connection():
    password = os.environ["DB_PASSWORD"].replace("}", "}}")

    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={os.getenv('DB_SERVER')};"
        f"DATABASE={os.getenv('DB_NAME')};"
        f"UID={os.getenv('DB_USER')};"
        "PWD={" + password + "};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;",
        timeout=5
    )


# جلب البيانات من قاعدة البيانات
def fetch_all(query, params=()):
    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(query, params)

        columns = [
            column[0] for column in cursor.description
        ]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    finally:
        conn.close()


# جلب سجل واحد
def fetch_one(query, params=()):
    rows = fetch_all(query, params)

    return rows[0] if rows else None


# تنفيذ الإضافة والتعديل والحذف
def execute_query(query, params=()):
    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(query, params)

        affected = cursor.rowcount

        conn.commit()

        return affected

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# اختبار الاتصال
if __name__ == "__main__":
    try:
        result = fetch_one(
            "SELECT DB_NAME() AS DatabaseName"
        )

        print("Connection Successful!")
        print(result)

    except Exception as error:
        print(error)
