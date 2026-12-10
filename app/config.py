import configparser
import sys
from pathlib import Path


def external_config_path():
    """Путь к config.ini рядом с EXE в сборке и в корне проекта в исходниках.

    В режиме onedir PyInstaller кладёт запускаемый файл в dist/ShoeStore, а
    рядом создаёт каталог _internal. Конфигурацию держим вне _internal, чтобы
    её можно было править без пересборки, поэтому базой служит каталог EXE.
    """
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent
    return base / "config.ini"


CONFIG_PATH = external_config_path()


class ConfigError(Exception):
    pass


def load_database_config(path=CONFIG_PATH):
    parser = configparser.ConfigParser()
    if not parser.read(path, encoding="utf-8"):
        raise ConfigError("Файл config.ini не найден. Скопируйте config.ini.example в config.ini.")
    if "database" not in parser:
        raise ConfigError("В config.ini нет раздела [database].")
    section = parser["database"]
    try:
        return {
            "host": section["host"],
            "port": section["port"],
            "dbname": section["name"],
            "user": section["user"],
            "password": section["password"],
        }
    except KeyError as error:
        raise ConfigError(f"В разделе [database] не задан параметр {error}.") from error
