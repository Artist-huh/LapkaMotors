from datetime import date, datetime, timedelta
from pathlib import Path
import sqlite3

from data import db_api

from runtime_paths import data_path

LOCAL_DB_PATH = data_path("lapka_local.db")

class CloudDatabase:
    """Локальное хранилище автомобилей, обслуживания, напоминаний и расходов."""

    def __init__(self, user_id=None, db_path: Path | str | None = None):
        if user_id is None:
            current_user = db_api.get_current_user()
            if isinstance(current_user, dict):
                user_id = current_user.get("id") or current_user.get("username")

        if not user_id:
            raise RuntimeError(
                "Для работы с базой данных необходимо войти в аккаунт."
            )

        self.user_id = str(user_id)
        self.db_path = Path(db_path) if db_path is not None else LOCAL_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    brand TEXT NOT NULL,
                    model TEXT NOT NULL,
                    year INTEGER,
                    mileage INTEGER NOT NULL DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    car_id INTEGER NOT NULL,
                    service_type TEXT NOT NULL,
                    service_date TEXT NOT NULL,
                    mileage INTEGER NOT NULL DEFAULT 0,
                    interval_days INTEGER,
                    interval_km INTEGER,
                    note TEXT NOT NULL DEFAULT ''
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    car_id INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    expense_date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    mileage INTEGER NOT NULL DEFAULT 0,
                    note TEXT NOT NULL DEFAULT ''
                )
            """)

    @staticmethod
    def _to_iso_date(value):
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()

        value = str(value).strip()
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return datetime.strptime(value, "%d.%m.%Y").date().isoformat()

    @staticmethod
    def _display_date(value):
        if not value:
            return ""
        return date.fromisoformat(str(value)[:10]).strftime("%d.%m.%Y")

    # =====================================================
    # АВТОМОБИЛИ
    # =====================================================
    def cars(self):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, user_id, brand, model, year, mileage
                FROM cars
                WHERE user_id = ?
                ORDER BY id ASC
                """,
                (self.user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_car(self, brand, model, year, mileage):
        if mileage < 0:
            raise ValueError("Пробег не может быть отрицательным")

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO cars (user_id, brand, model, year, mileage)
                VALUES (?, ?, ?, ?, ?)
                """,
                (self.user_id, brand, model, year, mileage),
            )
            return cursor.lastrowid

    def update_car(self, car_id, brand, model, year, mileage):
        if mileage < 0:
            raise ValueError("Пробег не может быть отрицательным")

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE cars
                SET brand = ?, model = ?, year = ?, mileage = ?
                WHERE id = ? AND user_id = ?
                """,
                (brand, model, year, mileage, car_id, self.user_id),
            )

    def set_mileage(self, car_id, mileage):
        if mileage < 0:
            raise ValueError("Пробег не может быть отрицательным")

        with self._connect() as conn:
            current = conn.execute(
                "SELECT mileage FROM cars WHERE id = ? AND user_id = ?",
                (car_id, self.user_id),
            ).fetchone()

            if current is None:
                raise ValueError("Автомобиль не найден")

            if mileage < current["mileage"]:
                raise ValueError("Новый пробег меньше сохранённого")

            conn.execute(
                "UPDATE cars SET mileage = ? WHERE id = ? AND user_id = ?",
                (mileage, car_id, self.user_id),
            )

    def delete_car(self, car_id):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM records WHERE car_id = ? AND user_id = ?",
                (car_id, self.user_id),
            )
            conn.execute(
                "DELETE FROM expenses WHERE car_id = ? AND user_id = ?",
                (car_id, self.user_id),
            )
            conn.execute(
                "DELETE FROM cars WHERE id = ? AND user_id = ?",
                (car_id, self.user_id),
            )

    # =====================================================
    # ОБСЛУЖИВАНИЕ И НАПОМИНАНИЯ
    # =====================================================
    def add_record(self, car_id, service, when, mileage, days, km, note):
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO records (
                    user_id, car_id, service_type, service_date,
                    mileage, interval_days, interval_km, note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self.user_id,
                    car_id,
                    service,
                    self._to_iso_date(when),
                    mileage,
                    days,
                    km,
                    note or "",
                ),
            )
            return cursor.lastrowid

    def records(self, car_id=None):
        query = """
            SELECT id, car_id, service_type, service_date, mileage, interval_days, interval_km, note
            FROM records
            WHERE user_id = ?
        """
        params: list = [self.user_id]

        if car_id is not None:
            query += " AND car_id = ?"
            params.append(car_id)

        query += " ORDER BY service_date DESC, id DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        cars_by_id = {car["id"]: car for car in self.cars()}
        result = []

        for row in rows:
            car = cars_by_id.get(row["car_id"])
            if not car:
                continue

            result.append({
                "id": row["id"],
                "car_id": row["car_id"],
                "service": row["service_type"],
                "date": self._display_date(row["service_date"]),
                "mileage": row["mileage"],
                "interval_days": row["interval_days"],
                "interval_km": row["interval_km"],
                "note": row["note"] or "",
                "brand": car["brand"],
                "model": car["model"],
            })

        return result

    def due(self, car_id, mileage_now):
        today = date.today()

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT service_type, service_date, mileage, interval_days, interval_km
                FROM records
                WHERE user_id = ? AND car_id = ?
                ORDER BY service_date DESC, id DESC
                """,
                (self.user_id, car_id),
            ).fetchall()

        latest = {}
        for row in rows:
            service = row["service_type"]
            if service not in latest:
                latest[service] = row

        items = []
        for row in latest.values():
            last = date.fromisoformat(row["service_date"])
            days = row["interval_days"]
            km = row["interval_km"]

            due_date = last + timedelta(days=days) if days else None
            due_km = (row["mileage"] + km) if km else None

            parts = []
            overdue = False

            if due_date:
                delta = (due_date - today).days
                parts.append(
                    "срок наступил" if delta <= 0 else f"через {delta} дн."
                )
                overdue = overdue or delta <= 0

            if due_km is not None:
                remain = due_km - mileage_now
                parts.append(
                    "пробег достигнут"
                    if remain <= 0
                    else f"через {remain:,} км".replace(",", " ")
                )
                overdue = overdue or remain <= 0

            if parts:
                items.append({
                    "service": row["service_type"],
                    "status": "  •  ".join(parts),
                    "overdue": overdue,
                })

        return items

    def delete_record(self, record_id):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM records WHERE id = ? AND user_id = ?",
                (record_id, self.user_id),
            )

    # =====================================================
    # РАСХОДЫ
    # =====================================================
    def add_expense(self, car_id, category, when, amount, mileage, note=""):
        if amount <= 0:
            raise ValueError("Сумма должна быть больше нуля")
        if mileage < 0:
            raise ValueError("Пробег не может быть отрицательным")

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO expenses (
                    user_id, car_id, category, expense_date, amount, mileage, note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self.user_id,
                    car_id,
                    category,
                    self._to_iso_date(when),
                    amount,
                    mileage,
                    note or "",
                ),
            )
            return cursor.lastrowid

    def expenses(self, car_id=None):
        query = """
            SELECT id, car_id, category, expense_date, amount, mileage, note
            FROM expenses
            WHERE user_id = ?
        """
        params: list = [self.user_id]

        if car_id is not None:
            query += " AND car_id = ?"
            params.append(car_id)

        query += " ORDER BY expense_date DESC, id DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        cars_by_id = {car["id"]: car for car in self.cars()}
        result = []

        for row in rows:
            car = cars_by_id.get(row["car_id"])
            if not car:
                continue

            result.append({
                "id": row["id"],
                "car_id": row["car_id"],
                "category": row["category"],
                "date": self._display_date(row["expense_date"]),
                "amount": row["amount"],
                "mileage": row["mileage"],
                "note": row["note"] or "",
                "brand": car["brand"],
                "model": car["model"],
            })

        return result

    def expense_total(self, car_id=None):
        query = "SELECT amount FROM expenses WHERE user_id = ?"
        params: list = [self.user_id]

        if car_id is not None:
            query += " AND car_id = ?"
            params.append(car_id)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return sum(float(row["amount"]) for row in rows)

    def delete_expense(self, expense_id):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM expenses WHERE id = ? AND user_id = ?",
                (expense_id, self.user_id),
            )