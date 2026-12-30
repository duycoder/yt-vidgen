"""Download public-domain Natural Earth shaded relief terrain, country borders, rivers, and lakes."""
import io
import urllib.request
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parent / "map_assets"
OUT.mkdir(parents=True, exist_ok=True)
UA = "VidgenPomegranateDoc/1.0 (Natural Earth public domain cartography)"

GEOJSONS = {
    "borders_50m.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_boundary_lines_land.geojson",
    "rivers_50m.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_rivers_lake_centerlines.geojson",
    "lakes_50m.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_lakes.geojson",
    "coastline_50m.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_coastline.geojson",
}

# Try Natural Earth 50m Shaded Relief + Land Cover + Water (10800x5400 public domain raster)
RASTER_URLS = [
    ("NE2_50M_SR_W.zip", "https://naciscdn.org/naturalearth/50m/raster/NE2_50M_SR_W.zip"),
    ("HYP_50M_SR_W.zip", "https://naciscdn.org/naturalearth/50m/raster/HYP_50M_SR_W.zip"),
]


def download(url: str, dest: Path):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    print(f"[OK] {dest.name} ({len(data)/1024/1024:.2f} MB)", flush=True)


def main():
    for fname, url in GEOJSONS.items():
        dest = OUT / fname
        if dest.exists() and dest.stat().st_size > 1000:
            print(f"[CACHED] {fname}")
            continue
        try:
            download(url, dest)
        except Exception as e:
            print(f"[ERR] {fname}: {e}", flush=True)

    # Download one high-res Natural Earth shaded relief + vegetation/mountain raster
    tif_out = OUT / "terrain_50m.tif"
    jpg_out = OUT / "terrain_50m.jpg"
    if not tif_out.exists() and not jpg_out.exists():
        for zname, url in RASTER_URLS:
            try:
                print(f"Fetching {url} ...", flush=True)
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=90) as r:
                    raw = r.read()
                print(f"Downloaded {zname} ({len(raw)/1024/1024:.1f} MB), extracting tif...", flush=True)
                with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                    tifs = [n for n in zf.namelist() if n.lower().endswith(".tif")]
                    assert tifs, f"No tif inside {zname}"
                    tif_out.write_bytes(zf.read(tifs[0]))
                print(f"[OK] Extracted {tifs[0]} -> {tif_out.name} ({tif_out.stat().st_size/1024/1024:.1f} MB)", flush=True)
                break
            except Exception as e:
                print(f"[WARN] {zname} failed: {e}", flush=True)
    else:
        print("[CACHED] terrain raster exists")


if __name__ == "__main__":
    main()
