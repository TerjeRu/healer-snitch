"""Builds dist/HealerSnitch-<version>.zip for CurseForge: python scripts/package.py"""
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "HealerSnitch"

version = re.search(r"^## Version: (\S+)", (ADDON / "HealerSnitch.toc").read_text("utf8"), re.M)[1]
target = ROOT / "dist" / f"HealerSnitch-{version}.zip"
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
    for file in sorted(f for f in ADDON.rglob("*") if f.is_file()):
        out.write(file, file.relative_to(ROOT))
    out.write(ROOT / "LICENSE", "HealerSnitch/LICENSE")
print(target)
