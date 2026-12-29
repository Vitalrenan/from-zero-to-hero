"""Takes the icons of the skill out of the package @tabler/icons (MIT). Only needed to add an icon:

python -I dev/make_icons.py <icons.tgz>
"""
import json
import re
import sys
import tarfile
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "plugin/skills/from-zero-to-hero" / "assets"
PAGES = """layout-dashboard route topology-star-3 clipboard-check arrow-left arrow-right chevron-down chevron-right notes file-text
message-question x check clock flame target-arrow calendar-event refresh flag flag-3 trophy plus minus bulb book-2 table chart-line
device-mobile device-desktop alert-triangle player-play repeat confetti star arrows-left-right send world pencil map-pin list-check
folder settings moon sun eye eye-off player-pause"""
WORLD = """
nurse stethoscope heart-rate-monitor school chalkboard gavel scale building-bridge chef-hat code building-store palette shield rocket
tractor plane news microscope flask brain briefcase tools
run ball-football ball-basketball ball-volleyball ball-tennis bike swimming barbell tools-kitchen-2 brush needle-thread plant-2 hammer
device-gamepad-2 chess dice-5 puzzle luggage book camera trekking microphone-2 grill heart-handshake fish yoga skateboarding
device-tv device-tv-old masks-theater music movie perfume steering-wheel math hourglass building-monument building-castle cpu hanger paw
planet car leaf dog cat coffee building-bank coins motorbike ball-american-football ball-baseball beach scissors guitar-pick shoe"""


def main(icons):
    out = {}
    with tarfile.open(icons) as t:
        for name in sorted({*PAGES.split(), *WORLD.split()}):
            try:
                svg = t.extractfile(f"package/icons/outline/{name}.svg").read().decode()
            except KeyError:
                sys.exit(f"{name} is not in the package")
            body = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
            body = re.sub(r"\s*\n\s*", "", re.search(r"<svg[^>]*>(.*)</svg>", body, re.S)[1])
            if not re.fullmatch(r'(<(path|circle|rect|line|polyline|ellipse)( [a-z0-9-]+="[^"<>]*")+ ?/>)+', body):
                sys.exit(f"{name} has something else than shapes: {body}")
            out[name] = body
        (ASSETS / "licences/tabler-icons.txt").write_bytes(t.extractfile("package/LICENSE").read().replace(b"\r\n", b"\n"))
    text = "{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n"
    (ASSETS / "icons.json").write_text(text, "utf-8", newline="\n")
    print(len(out), "icons,", len(text) // 1024, "KB")


if __name__ == "__main__":
    main(*sys.argv[1:])
