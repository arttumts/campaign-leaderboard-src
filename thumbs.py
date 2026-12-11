"""Small map thumbnails, served with the site.

Nadeo's map thumbnails are ~1 MB images. Shrunk to 54 px by the browser they look jagged, and loading them through an
image proxy was slow and sometimes left the box empty. This makes each map's small copy once (216x128, i.e. the
54x32 box at 4x, Lanczos-resampled) and keeps it in state/thumbs/<map id>.jpg (and a 560x330 copy for the home page's cards in state/thumbs-m/), which is saved with the rest of the
state. The site build copies the folders to data/th/ and data/tm/.

No login needed: core.trackmania.nadeo.live/maps/<id>/thumbnail.jpg is public. At most MAX_THUMBS new ones a run
(the first run catches up over a few runs); a map whose image fails is tried again next run.
"""
import io
import json
import os
import sys
import time
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).parent
STATE = ROOT / "state"
# folder in state/ -> size. thumbs: the 54x32 list box at 4x; thumbs-m: the home page's map cards (280x165 at 2x)
SIZES = {"thumbs": (216, 128), "thumbs-m": (560, 330)}
MAX_THUMBS = int(os.environ.get("MAX_THUMBS", "800"))


def main():
    try:
        info = json.loads((STATE / "mapinfo.json").read_text())
    except (OSError, ValueError):
        print("No mapinfo.json: no thumbnails to make"); return
    for d in SIZES:
        (STATE / d).mkdir(parents=True, exist_ok=True)
    ids = sorted({v["id"] for v in info.values() if isinstance(v, dict) and v.get("id")})
    missing = lambda i: [d for d in SIZES if not (STATE / d / f"{i}.jpg").exists()]
    todo = [i for i in ids if missing(i)]
    print(f"{len(ids)} maps, {len(todo)} without a thumbnail")
    s = requests.Session()
    s.headers["User-Agent"] = os.environ.get("NADEO_USER_AGENT") or "campaign-points thumbnails"
    made = 0
    for mid in todo[:MAX_THUMBS]:
        try:
            r = s.get(f"https://core.trackmania.nadeo.live/maps/{mid}/thumbnail.jpg", timeout=30)
            r.raise_for_status()
            src = Image.open(io.BytesIO(r.content)).convert("RGB")
            for d in missing(mid):
                W, H = SIZES[d]
                # cover-crop to the box's shape, centred, then resample down in one Lanczos step
                im, (sw, sh) = src, src.size
                if sw / sh > W / H:
                    cw = round(sh * W / H); im = im.crop(((sw - cw) // 2, 0, (sw - cw) // 2 + cw, sh))
                else:
                    ch = round(sw * H / W); im = im.crop((0, (sh - ch) // 2, sw, (sh - ch) // 2 + ch))
                im.resize((W, H), Image.LANCZOS).save(STATE / d / f"{mid}.jpg", "JPEG", quality=82, optimize=True, progressive=True)
            made += 1
        except Exception as e:  # one bad image never stops the run
            print(f"  {mid}: {e}", file=sys.stderr)
        time.sleep(0.2)
    print(f"made {made} thumbnails")


if __name__ == "__main__":
    main()
