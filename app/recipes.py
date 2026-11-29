import json
import threading
import time

from . import state
from .config import RECIPE_FILE
DEFAULT_RECIPES = {
    "DWC Lettuce": {"ph": 5.8, "ec": 1.2, "weeks": 6},
    "NFT Basil": {"ph": 6.0, "ec": 1.4, "weeks": 8},
}
START_TIME = time.time()


def load_recipes():
    try:
        with RECIPE_FILE.open(encoding="utf-8-sig") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return dict(DEFAULT_RECIPES)


def save_recipe(name, ph, ec, weeks):
    if not name or not name.strip() or weeks <= 0:
        raise ValueError("invalid recipe")
    recipes = load_recipes()
    recipes[name.strip()] = {"ph": ph, "ec": ec, "weeks": weeks}
    with RECIPE_FILE.open("w", encoding="utf-8") as handle:
        json.dump(recipes, handle, indent=2)
        handle.write("\n")


def current_recipe():
    return state.value("system/recipe", "None")


def scheduler():
    while True:
        name = current_recipe()
        recipe = load_recipes().get(name, {})
        state.update("system/recipe", name)
        state.update("system/week", int((time.time() - START_TIME) // (7 * 86400)) + 1)
        if "ph" in recipe:
            state.update("target/ph", recipe["ph"])
        if "ec" in recipe:
            state.update("target/ec", recipe["ec"])
        time.sleep(3600)


def start_recipes():
    threading.Thread(target=scheduler, name="recipes", daemon=True).start()
