"""Weekly refresh for the Route Studio website (run by .github/workflows/refresh.yml, or by hand).
Downloads the NaPTAN stops, the operator's BODS timetables and OpenStreetMap, and rebuilds naptan/, bods/ and
mapdata/ (map squares around every stop the operator's routes call at, so new routes get maps automatically).
Settings are in config.json: operator (as named in BODS), regions (BODS regional GTFS files; "all" checks every
region), osm_extract (the Geofabrik extract to cut the map squares from)."""
import json, os, shutil, subprocess, sys, urllib.request, zipfile, io, csv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = os.path.join(ROOT, "tools"); W = os.path.join(ROOT, ".work")
cfg = json.load(open(os.path.join(ROOT, "config.json")))
ALL = ["east_anglia", "east_midlands", "london", "north_east", "north_west", "scotland", "south_east", "south_west", "wales", "west_midlands", "yorkshire"]
os.makedirs(W, exist_ok=True)
def get(url, path):
    print("download", url, flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "route-studio-refresh"})
    with urllib.request.urlopen(req, timeout=900) as r, open(path, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
    return path
run = lambda *a: subprocess.run([sys.executable, *a], check=True)

# NaPTAN: every stop, split by area
stops = get("https://naptan.api.dft.gov.uk/v1/access-nodes?dataFormat=csv", os.path.join(W, "Stops.csv"))
shutil.rmtree(os.path.join(ROOT, "naptan"), ignore_errors=True)
run(os.path.join(T, "naptan_areas.py"), stops, os.path.join(ROOT, "naptan"))

# BODS timetables for the operator
regions = ALL if cfg.get("regions") == "all" else cfg["regions"]
out = os.path.join(W, "bods"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
found = []
for r in regions:
    z = get(f"https://data.bus-data.dft.gov.uk/timetable/download/gtfs-file/{r}/", os.path.join(W, f"{r}.zip"))
    names = [a["agency_name"].strip().lower() for a in csv.DictReader(io.TextIOWrapper(zipfile.ZipFile(z).open("agency.txt"), encoding="utf-8-sig"))]
    if cfg["operator"].lower() in names:
        run(os.path.join(T, "bods_extract.py"), z, stops, out, r, cfg["operator"])
        run(os.path.join(T, "bods_paths.py"), z, os.path.join(out, f"paths-{r}.json"), cfg["operator"])
        found.append(r)
    os.remove(z)
if not found: sys.exit(f"{cfg['operator']} wasn't found in any BODS region")
run(os.path.join(T, "bods_merge.py"), out, *found)
dst = os.path.join(ROOT, "bods"); shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
keep = {g["file"] for g in json.load(open(os.path.join(out, "index.json")))["groups"]} | {"index.json", "paths.json"}
for f in keep: shutil.copy(os.path.join(out, f), dst)   # only timetables in the index (border routes appear in two regions)
if cfg.get("regions") == "all": print("regions with this operator:", found)

# Extra timetables kept outside the BODS refresh (Hedingham and Konectbus): bods-extra/ holds their bundle of CSVs,
# their index entries and their route paths, and they are added back after every rebuild so the refresh never drops them
EX = os.path.join(ROOT, "bods-extra")
if os.path.isdir(EX):
    idx = json.load(open(os.path.join(dst, "index.json"))); pth = json.load(open(os.path.join(dst, "paths.json")))
    have = {g["file"] for g in idx["groups"]}
    extra = json.load(open(os.path.join(EX, "groups.json")))
    idx["groups"] += [g for g in extra["groups"] if g["file"] not in have]
    for k, v in extra.get("codes", {}).items(): idx["codes"].setdefault(k, v)
    if extra.get("operator_list"): idx["operator_list"] = extra["operator_list"]
    for k, pats in json.load(open(os.path.join(EX, "paths.json")))["routes"].items():
        cur = pth["routes"].setdefault(k, []); sigs = {json.dumps(p["stops"]) for p in cur}
        cur += [p for p in pats if json.dumps(p["stops"]) not in sigs]
    json.dump(idx, open(os.path.join(dst, "index.json"), "w"), indent=1)
    json.dump(pth, open(os.path.join(dst, "paths.json"), "w"), separators=(",", ":"))
    for f in os.listdir(EX):
        if f not in ("groups.json", "paths.json"): shutil.copy(os.path.join(EX, f), dst)

# Map squares from OpenStreetMap around every stop the routes call at
osm = get(f"https://download.geofabrik.de/{cfg.get('osm_extract', 'europe/united-kingdom/england')}-latest.osm.pbf", os.path.join(W, "extract.osm.pbf"))
run(os.path.join(T, "build_tiles.py"), osm, os.path.join(dst, "paths.json"), os.path.join(ROOT, "mapdata"), str(cfg.get("map_margin", 2)))
os.remove(osm)
