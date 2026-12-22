"""Draws the Healer Snitch icons, white with a black outline so the addon can tint them, and the README's icon guide.

Needs Pillow and a Chromium browser: python scripts/icons.py [browser]
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "HealerSnitch" / "icons"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
SIZE, SCALE = 64, 8


def solid(path):
    return f'<path d="{path}" fill="#fff" stroke="#000" stroke-width="9" stroke-linejoin="round" paint-order="stroke"/>'


def line(path, width):
    return "".join(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{w}"/>' for color, w in (("#000", width + 10), ("#fff", width)))


def ring(width):
    return "".join(f'<circle cx="50" cy="50" r="33" fill="none" stroke="{color}" stroke-width="{w}"/>' for color, w in (("#000", width + 9), ("#fff", width)))


def plus(x, y, arm, thick):
    return f'<path d="M{x - arm} {y}H{x + arm}M{x} {y - arm}V{y + arm}" stroke="#000" stroke-width="{thick}"/>'


ICONS = {
    "plus-healer": solid("M3 8H97L50 95Z") + plus(50, 35, 22, 18),
    "plus-possible": line("M16 17H84L50 82Z", 9),
    "plus-helper": '<circle cx="50" cy="50" r="43" fill="#fff" stroke="#000" stroke-width="7"/>' + plus(50, 50, 30, 18),
    "target-healer": ring(11) + line("M50 2V32M50 68V98M2 50H32M68 50H98", 11) + '<circle cx="50" cy="50" r="8" fill="#fff" stroke="#000" stroke-width="3"/>',
    "target-possible": ring(9),
    "heart": solid("M50 90C20 66 8 50 8 33C8 18 19 10 30 10C40 10 47 16 50 24C53 16 60 10 70 10C81 10 92 18 92 33C92 50 80 66 50 90Z"),
    "arrows-healer": line("M10 12L50 46L90 12M10 48L50 82L90 48", 17),
    "arrows-possible": line("M14 32L50 64L86 32", 15),
    "shield": solid("M50 6L90 18V46C90 70 74 86 50 95C26 86 10 70 10 46V18Z") + '<path d="M50 18V82C66 75 78 64 78 46V27Z" opacity=".35"/>',
    "skull": solid("M50 8C24 8 10 25 10 46C10 58 15 66 24 71V90H76V71C85 66 90 58 90 46C90 25 76 8 50 8Z")
    + '<ellipse cx="32" cy="48" rx="11" ry="12"/><ellipse cx="68" cy="48" rx="11" ry="12"/><path d="M50 58l6 11h-12zM38 77v13M50 77v13M62 77v13" stroke="#000" stroke-width="5"/>',
}

# The addon's own picture: the enemy icon with the friendly one beside it, on a dark background.
LOGO = ('<rect x="-4" y="-4" width="108" height="108" fill="#1d211f"/>'
        '<g transform="translate(4 8) scale(.72)">' + ICONS["plus-healer"].replace('"#fff"', '"#ff7a1f"') + "</g>"
        '<g transform="translate(58 56) scale(.38)">' + ICONS["plus-helper"].replace('"#fff"', '"#4cc3ff"') + "</g>")


# The README's guide to the icons: every set, each icon at its size in the game, above a nameplate.
# The sets and colours match Icons.lua, and the sizes match FIRST_SCALE and POSSIBLE_SCALE in Core.lua.
SETS = [("Healer plus", "plus-healer", "plus-possible", "plus-helper"),
        ("Target and heart", "target-healer", "target-possible", "heart"),
        ("Arrows and shield", "arrows-healer", "arrows-possible", "shield"),
        ("Skull and heart", "skull", "skull", "heart")]
ORANGE, WHITE, BLUE = "#ff7a1f", "#f5f2e8", "#4dc2ff"
COLUMNS = [("Top healer", ORANGE, 1.3, True, "enemy"), ("Enemy healer", ORANGE, 1, False, "enemy"),
           ("Might be a healer", WHITE, 0.65, False, "enemy"), ("Heals you", BLUE, 1, False, "friend")]
GUIDE_WIDTH, GUIDE_HEIGHT, ICON = 880, 470, 50


def guide_page():
    def cell(name, color, scale, first, plate):
        size = round(ICON * scale)
        number = '<b>1</b>' if first else ""
        return (f'<div class="cell"><div class="mark"><svg viewBox="-4 -4 108 108" width="{size}" height="{size}">'
                f'{ICONS[name].replace(chr(34) + "#fff" + chr(34), chr(34) + color + chr(34))}</svg>{number}</div>'
                f'<i class="{plate}"></i></div>')
    head = '<div></div>' + "".join(f'<h2 style="color:{color}">{title}</h2>' for title, color, *_ in COLUMNS)
    rows = "".join(f'<h3>{title}{"<small>Default</small>" if i == 0 else ""}</h3>'
                   + "".join(cell(names[kind], *column[1:]) for kind, column in zip((0, 0, 1, 2), COLUMNS))
                   for i, (title, *names) in enumerate(SETS))
    return f"""<style>
*{{margin:0;box-sizing:border-box}}
body{{width:{GUIDE_WIDTH}px;height:{GUIDE_HEIGHT}px;font-family:Inter,"Segoe UI",sans-serif}}
main{{height:100%;padding:30px 34px;border-radius:18px;background:#1d211f;display:grid;
  grid-template-columns:190px repeat(4,1fr);grid-template-rows:24px repeat(4,1fr);align-items:end}}
h2{{font-size:15px;font-weight:600;text-align:center;align-self:start}}
h3{{font-size:16px;font-weight:500;color:#d9dcd6;padding-bottom:34px;display:flex;align-items:center;gap:10px}}
small{{font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:#9aa39c;
  border:1px solid #4a524c;border-radius:6px;padding:2px 6px}}
.cell{{display:flex;flex-direction:column;align-items:center;gap:6px;padding-bottom:10px}}
.mark{{position:relative;display:flex}}
svg{{display:block}}
b{{position:absolute;left:100%;top:50%;transform:translateY(-50%);margin-left:4px;font-size:24px;font-weight:800;color:#fff;
  -webkit-text-stroke:5px #000;paint-order:stroke}}
i{{display:block;width:96px;height:9px;border-radius:2px;border:1px solid #000}}
.enemy{{background:linear-gradient(#d6362a,#9c1f17)}}
.friend{{background:linear-gradient(#3fbf4c,#25832f)}}
</style><main>{head}{rows}</main>"""


def guide(browser):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page, shot = Path(folder, "guide.html"), Path(folder, "guide.png")
        page.write_text(guide_page(), "utf8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        "--force-device-scale-factor=2", f"--user-data-dir={folder}/profile",
                        f"--window-size={GUIDE_WIDTH},{GUIDE_HEIGHT}", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True, timeout=60)
        Image.open(shot).save(OUT.parent.parent / "images" / "icon-guide.png", optimize=True)


def main():
    browser = sys.argv[1] if len(sys.argv) > 1 else EDGE
    guide(browser)
    big, count = SIZE * SCALE, len(ICONS) + 1
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page, shot = Path(folder, "icons.html"), Path(folder, "icons.png")
        page.write_text("<style>*{margin:0}svg{display:block}</style>" + "".join(
            f'<svg viewBox="-4 -4 108 108" width="{big}" height="{big}">{icon}</svg>' for icon in [*ICONS.values(), LOGO]), "utf8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        f"--user-data-dir={folder}/profile", f"--window-size={big},{big * count}", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True, timeout=60)
        sheet = Image.open(shot).convert("RGBA")
    if sheet.size != (big, big * count):
        raise SystemExit(f"Unexpected picture size {sheet.size}.")
    for i, name in enumerate(ICONS):
        sheet.crop((0, i * big, big, (i + 1) * big)).resize((SIZE, SIZE), Image.LANCZOS).save(OUT / f"{name}.tga")
    logo = sheet.crop((0, big * len(ICONS), big, big * count))
    logo.resize((SIZE, SIZE), Image.LANCZOS).save(OUT / "logo.tga")
    logo.convert("RGB").save(OUT.parent.parent / "images" / "logo.png")


if __name__ == "__main__":
    main()
