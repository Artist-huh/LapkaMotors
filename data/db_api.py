import shutil
import json
from pathlib import Path
import sqlite3
import bcrypt

from runtime_paths import data_path, app_data_path

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = data_path("lapka_api.db")
SESSION_FILE = app_data_path() / "session_user.json"

# Перенос существующей базы и сессии при первом запуске
old_db = BASE_DIR / "lapka_api.db"
old_session = BASE_DIR / "session_user.json"

if not DB_PATH.exists() and old_db.exists():
    shutil.copy2(old_db, DB_PATH)

if not SESSION_FILE.exists() and old_session.exists():
    shutil.copy2(old_session, SESSION_FILE)


def _connect() -> sqlite3.Connection:
  conn = sqlite3.connect(DB_PATH)
  conn.row_factory = sqlite3.Row
  return conn


def init_database() -> None:
  """Создаёт таблицу пользователей, если её ещё нет."""
  with _connect() as conn:
    conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


def hash_password(password: str) -> str:
  """Хэширует пароль через bcrypt."""
  return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode(
      "utf-8"
  )


def verify_password(password: str, password_hash: str) -> bool:
  """Проверяет пароль по хэшу из БД."""
  return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def save_session(user: dict) -> None:
  """Сохраняет активную сессию пользователя."""
  SESSION_FILE.write_text(
      json.dumps(user, ensure_ascii=False, indent=2), encoding="utf-8"
  )


def get_current_user() -> dict | None:
  """Возвращает сохранённого пользователя или None, если сессии нет."""
  if not SESSION_FILE.exists():
    return None
  try:
    data = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) and data.get("username") else None
  except Exception:
    return None


def logout_user() -> None:
  """Очищает сохранённую сессию при выходе из аккаунта."""
  if SESSION_FILE.exists():
    SESSION_FILE.unlink()


# =========================================================
# PYTHON API
# =========================================================


def register_user(username: str, password: str) -> dict:
  """Регистрация пользователя по имени и паролю."""
  clear_username = username.strip()

  if not clear_username:
    return {"ok": False, "error": "Введите имя"}
  if len(password) < 4:
    return {"ok": False, "error": "Пароль должен быть не короче 4 символов"}

  pw_hash = hash_password(password)

  try:
    with _connect() as conn:
      cursor = conn.execute(
          "INSERT INTO users (username, password_hash) VALUES (?, ?)",
          (clear_username, pw_hash),
      )
      user_id = cursor.lastrowid
    user = {
        "id": user_id,
        "username": clear_username,
    }
    save_session(user)
    return {"ok": True, "user": user}
  except sqlite3.IntegrityError:
    return {"ok": False, "error": "Пользователь с таким именем уже существует"}


def login_user(username: str, password: str) -> dict:
  """Вход по имени и паролю."""
  clear_username = username.strip()
  if not clear_username or not password:
    return {"ok": False, "error": "Введите имя и пароль"}

  with _connect() as conn:
    row = conn.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (clear_username,),
    ).fetchone()

  if row is None or not verify_password(password, row["password_hash"]):
    return {"ok": False, "error": "Неверное имя или пароль"}

  user = {
      "id": row["id"],
      "username": row["username"],
  }
  save_session(user)
  return {"ok": True, "user": user}
