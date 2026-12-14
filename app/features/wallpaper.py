"""Wallpapers: adlerOS's own, yours (WALLPAPER_DIR), and the one you chose."""
import re

from core.config import BUILTIN_WALLPAPERS, DEFAULT_WALLPAPER, IMAGE_SUFFIXES, WALLPAPER_DIR
from core.settings import install_setting, load_settings
from features.files import locate



def wallpaper_dirs():
    """Where your wallpapers are: a folder in your storage (WALLPAPER_DIR in the
    settings file, Other/Wallpapers if it isn't set), and the wallpaper/
    folder next to adlerOS."""
    rel = install_setting("WALLPAPER_DIR", "Other/Wallpapers").strip("/")
    _, folder = locate(f"/user/{rel}")
    return [d for d in (folder, WALLPAPER_DIR) if d and d.is_dir()]


def custom_wallpapers():
    found, names = [], set()
    for folder in wallpaper_dirs():
        try:
            pics = sorted(p for p in folder.iterdir()
                          if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES and not p.name.startswith("."))
        except OSError:
            continue
        for p in pics:
            if p.name not in names:  # the same name in both: the storage folder's
                names.add(p.name)
                found.append(p)
    return found


def wallpaper_options():
    options = [{"id": k, "name": name} for k, (name, _) in BUILTIN_WALLPAPERS.items()]
    for p in custom_wallpapers():
        options.append({"id": f"mine:{p.name}", "name": re.sub(r"[-_]+", " ", p.stem)})
    return options


def wallpaper_path(wallpaper_id):
    if wallpaper_id in BUILTIN_WALLPAPERS:
        return BUILTIN_WALLPAPERS[wallpaper_id][1]
    if isinstance(wallpaper_id, str) and wallpaper_id.startswith("mine:"):
        return next((p for p in custom_wallpapers() if p.name == wallpaper_id[5:]), None)
    return None


def selected_wallpaper_id():
    chosen = load_settings().get("wallpaper")
    if wallpaper_path(chosen):
        return chosen
    # Not chosen yet: your own image if you added one, else the built-in.
    mine = custom_wallpapers()
    return f"mine:{mine[0].name}" if mine else DEFAULT_WALLPAPER
