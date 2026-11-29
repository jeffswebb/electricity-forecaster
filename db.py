import sqlite3

DB_NAME = "electricity_logs.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                log_date TEXT NOT NULL,
                fan_hours REAL NOT NULL,
                pc_hours REAL NOT NULL,
                cooker_hours REAL NOT NULL,
                other_hours REAL NOT NULL,
                predicted_bill REAL NOT NULL,
                actual_bill REAL
            )
            """
        )
        conn.commit()


def add_log(log_date, fan_hours, pc_hours, cooker_hours, other_hours, predicted_bill, actual_bill=None):
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO usage_logs (
                log_date, fan_hours, pc_hours, cooker_hours, other_hours, predicted_bill, actual_bill
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (log_date, fan_hours, pc_hours, cooker_hours, other_hours, predicted_bill, actual_bill),
        )
        conn.commit()
        return cur.lastrowid


def update_actual_bill(log_id, actual_bill):
    with get_connection() as conn:
        conn.execute(
            "UPDATE usage_logs SET actual_bill = ? WHERE id = ?",
            (actual_bill, log_id),
        )
        conn.commit()


def delete_log(log_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM usage_logs WHERE id = ?", (log_id,))
        conn.commit()


def get_training_rows():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT fan_hours, pc_hours, cooker_hours, other_hours, actual_bill
            FROM usage_logs
            WHERE actual_bill IS NOT NULL
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_logs():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM usage_logs ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]