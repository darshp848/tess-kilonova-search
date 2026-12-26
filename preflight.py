"""Small archive checks from the Hydra I pilot. Run inside Codex Cloud."""
import hashlib
import io
import json
import zipfile
import requests
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

def get(url, **params):
    r = requests.get(url, params=params, timeout=(15, 120))
    r.raise_for_status()
    return r

def main():
    cat = get("https://vizier.cfa.harvard.edu/viz-bin/asu-tsv",
              **{"-source":"VII/291/gladep","-c":"159.18 -27.53","-c.rd":1,
                 "-out.all":"","-out.max":10000})
    if "1261235" not in cat.text or "RAJ2000" not in cat.text:
        raise ValueError("GLADE+ NGC 3309 missing")
    print("GLADE+ catalog OK", flush=True)
    api = "https://mast.stsci.edu/tesscut/api/v0.1/"
    q = dict(ra=159.148544, dec=-27.518431)
    coverage = get(api+"sector", **q).json()["results"]
    if not any(int(r["sector"]) == 36 for r in coverage):
        raise ValueError("S36 missing")
    data = get(api+"astrocut", **q, x=15, y=15, sector=36).content
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        name, = [n for n in z.namelist() if n.endswith(".fits")]
        raw = z.read(name)
    with fits.open(io.BytesIO(raw), memmap=False) as h:
        detector = [h[0].header[k] for k in ("SECTOR", "CAMERA", "CCD")]
        x,y = WCS(h[2].header).all_world2pix([[q["ra"],q["dec"]]],0)[0]
        d = h[1].data
        ok = (d["QUALITY"] == 0) & np.isfinite(d["TIME"]) & np.isfinite(d["FLUX"]).all((1,2))
        times = d["TIME"][ok]
        info = dict(detector=detector, name=name, sha256=hashlib.sha256(raw).hexdigest(),
                    usable=int(ok.sum()), xy=[float(x),float(y)], pilot_usable=3467)
        print(json.dumps(info), flush=True)
        if (detector != [36,2,4] or d["FLUX"].shape[1:] != (15,15)
                or not (5 <= x <= 9 and 5 <= y <= 9) or len(times) < 3000
                or not np.all(np.diff(times)>0) or np.ptp(times)<23):
            raise ValueError("Check detector geometry or cadence integrity")

if __name__ == "__main__":
    main()
