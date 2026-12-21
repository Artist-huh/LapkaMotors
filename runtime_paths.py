
import os
import sys
import shutil
from pathlib import Path


def resource_path(relative_path: str) -> Path:
    """Путь к файлам, включённым в сборку PyInstaller."""
    if getattr(sys, "frozen", False):
        base_path = Path(sys._MEIPASS)
    else:
        base_path = Path(__file__).resolve().parent

    return base_path / relative_path


def app_data_path() -> Path:
    """Папка для пользовательских данных приложения."""
    local_app_data = os.getenv("LOCALAPPDATA")

    if local_app_data:
        base_path = Path(local_app_data)
    else:
        base_path = Path.home() / "AppData" / "Local"

    directory = base_path / "LapkaMotors"
    directory.mkdir(parents=True, exist_ok=True)

    return directory


def data_path(filename: str) -> Path:
    """Путь к базе данных в пользовательской папке."""
    directory = app_data_path() / "data"
    directory.mkdir(parents=True, exist_ok=True)

    return directory / filename


def initialize_language_file() -> Path:
    """Создаёт файл настроек языка при первом запуске."""
    destination = app_data_path() / "language.txt"

    if not destination.exists():
        source = resource_path("language.txt")

        if source.exists():
            shutil.copy2(source, destination)
        else:
            destination.write_text("ru", encoding="utf-8")

    return destination
