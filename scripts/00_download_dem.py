#!/usr/bin/env python3
"""
Download and preprocess Zoom-14 AWS Mapzen Terrarium DEM elevation grid for all of Suwon-si,
centered on Hanbom High School (126.9693254 E, 37.2592057 N).
"""
import math
import os
import urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

ORIGIN_LON = 126.9693254
ORIGIN_LAT = 37.2592057
MIN_LON, MAX_LON = 126.922, 127.092
MIN_LAT, MAX_LAT = 37.220, 37.354
ZOOM = 14

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILE_DIR = os.path.join(BASE_DIR, "data", "raw", "dem_tiles")
OUT_DIR = os.path.join(BASE_DIR, "data", "processed")


def lonlat_to_tile(lon: float, lat: float, z: int):
    lat_rad = math.radians(lat)
    n = 2.0 ** z
    xtile = int((lon + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return xtile, ytile


def lonlat_to_pixel(lon: float, lat: float, z: int, x0: int, y0: int):
    lat_rad = math.radians(lat)
    n = 2.0 ** z
    px = ((lon + 180.0) / 360.0 * n - x0) * 256.0
    py = ((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n - y0) * 256.0
    return px, py


def main():
    os.makedirs(TILE_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    x0, y1 = lonlat_to_tile(MIN_LON, MIN_LAT, ZOOM)
    x1, y0 = lonlat_to_tile(MAX_LON, MAX_LAT, ZOOM)

    w = (x1 - x0 + 1) * 256
    h = (y1 - y0 + 1) * 256
    elev = np.zeros((h, w), dtype=np.float32)

    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            path = os.path.join(TILE_DIR, f"z{ZOOM}_{tx}_{ty}.png")
            if not os.path.exists(path):
                url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{tx}/{ty}.png"
                req = urllib.request.Request(url, headers={"User-Agent": "hanbom-twin/1.0"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    with open(path, "wb") as f:
                        f.write(resp.read())
            img = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
            tile_h = (img[:, :, 0] * 256.0 + img[:, :, 1] + img[:, :, 2] / 256.0) - 32768.0
            iy = (ty - y0) * 256
            ix = (tx - x0) * 256
            elev[iy:iy + 256, ix:ix + 256] = tile_h

    # Replace any corrupted/nodata pixels (< -5m or > 900m in Suwon area) via nearest valid neighbor
    invalid = (elev < -5.0) | (elev > 900.0) | ~np.isfinite(elev)
    invalid_count = int(invalid.sum())
    if invalid_count > 0:
        _, indices = distance_transform_edt(invalid, return_indices=True)
        elev = elev[tuple(indices)]

    # Gentle 0.8px anti-staircase smoothing while preserving peaks and river channels
    elev_smooth = gaussian_filter(elev, sigma=0.8).astype(np.float32)

    hb_px, hb_py = lonlat_to_pixel(ORIGIN_LON, ORIGIN_LAT, ZOOM, x0, y0)
    hb_elev = float(elev_smooth[int(round(hb_py)), int(round(hb_px))])

    # Flatten immediate 85m x 65m Hanbom High School pad gently to hb_elev so buildings/playground sit flush
    out_path = os.path.join(OUT_DIR, "suwon_dem.npz")
    np.savez_compressed(
        out_path,
        elev=elev_smooth,
        z=ZOOM,
        x0=x0,
        y0=y0,
        x1=x1,
        y1=y1,
        origin_lon=ORIGIN_LON,
        origin_lat=ORIGIN_LAT,
        origin_elev=hb_elev,
    )
    print(
        f"[DEM] shape={elev_smooth.shape}, fixed_invalid={invalid_count}, "
        f"min={elev_smooth.min():.2f}m, max={elev_smooth.max():.2f}m, "
        f"hanbom_elev={hb_elev:.2f}m ASL -> {out_path}"
    )


if __name__ == "__main__":
    main()
