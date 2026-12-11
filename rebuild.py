"""Rebuild data/ from the saved state only - no requests to Nadeo, TMX or anyone else.

Used by the "Deploy site" workflow, so a change to the site's data format goes live without a new fetch.
Keeps the "Last updated" time of the previous data/meta.json (the time the leaderboards were fetched)."""
import time

import fetch

fetch.WRITE_SNAPSHOT = False

L = fetch.load_json
campaigns = L(fetch.STATE / "campaigns.json", None)
acc = L(fetch.STATE / "accounts.json.gz", None)
if not campaigns or not acc:
    raise SystemExit("No saved state to rebuild from.")
generated = L(fetch.OUT / "meta.json", {}).get("generated", "")
extra = L(fetch.STATE / "extra_sets.json", {})
map_states = {m["uid"]: L(fetch.MAPS_DIR / f"{m['uid']}.json.gz", {})
              for c in campaigns + [c for cs in extra.values() for c in cs] for m in c["maps"]}
meta, _ = fetch.build_all(campaigns, extra, map_states, acc, fetch.zone_countries(None),
                          L(fetch.STATE / "names.json.gz", {}), generated, time.time(),
                          L(fetch.STATE / "mapinfo.json", {}), L(fetch.STATE / "tmx.json", {}),
                          L(fetch.STATE / "clubtags.json.gz", {"tags": {}})["tags"])
print(f"Rebuilt: {meta['players']} players, {len(meta['maps'])} maps (data from {generated or 'unknown'}).")
