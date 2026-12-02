"""Local high scores and settings, with support for the original best-score file."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def score_path():
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return home / "DungeonGenesis" / "scores.json"


def read_data(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def write_data(path, data):
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            json.dump(data, file)
        temporary.replace(path)
    except OSError:
        return False
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
    return True


def load_score():
    try:
        return max(0, int(read_data(score_path()).get("best", 0)))
    except (TypeError, ValueError, OverflowError):
        return 0


def load_scores():
    records = read_data(score_path()).get("runs", [])
    if not isinstance(records, list):
        return []
    return [r for r in records if isinstance(r, dict)
            and isinstance(r.get("score"), int) and isinstance(r.get("depth"), int)
            and isinstance(r.get("seed"), str) and isinstance(r.get("time"), (int, float))
            and 0 <= r["time"] < 10 ** 9]


def save_score(score, record=None):
    records = load_scores()
    if record and score:
        records = [old for old in records if old.get("id") != record["id"]]
        records.append(record)
        records.sort(key=lambda item: (-item["score"], -item["depth"], item["time"]))
    return write_data(score_path(), {"best": max(score, load_score()), "runs": records[:10]})


DEFAULTS = {"zoom": 2, "density": 3, "sound": True, "volume": 80,
            "screen_shake": True, "hold_attack": True, "large_labels": False}


def preferences():
    stored = read_data(score_path().with_name("settings.json"))
    settings = DEFAULTS.copy()
    for key, default in DEFAULTS.items():
        value = stored.get(key)
        if isinstance(default, bool) and isinstance(value, bool):
            settings[key] = value
        elif type(value) is int:
            upper = {"zoom": 2, "density": 3, "volume": 100}.get(key)
            if upper is not None and (0 if key == "volume" else 1) <= value <= upper:
                settings[key] = value
    return settings


def save_preferences(settings):
    return write_data(score_path().with_name("settings.json"), settings)
