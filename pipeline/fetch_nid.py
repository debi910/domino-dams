"""Download the full U.S. National Inventory of Dams (USACE, CC0) as a dated snapshot.

Run this on a machine that can reach nid.sec.usace.army.mil (some cloud proxies block it):
    python pipeline/fetch_nid.py
Writes data/nid/nid_<YYYY-MM-DD>.csv.gz plus a .sha256 file, so every later step is reproducible
against exactly this snapshot.
"""
import datetime, gzip, hashlib, pathlib, urllib.request

URL = "https://nid.sec.usace.army.mil/api/nation/csv"


def main():
    out = pathlib.Path(__file__).resolve().parents[1] / "data" / "nid"
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "domino-dams research client"})
    with urllib.request.urlopen(req, timeout=600) as r:
        raw = r.read()
    day = datetime.date.today().isoformat()
    path = out / f"nid_{day}.csv.gz"
    path.write_bytes(gzip.compress(raw, mtime=0))
    digest = hashlib.sha256(raw).hexdigest()
    (out / f"nid_{day}.sha256").write_text(f"{digest}  nid_{day}.csv (uncompressed)\nsource: {URL}\n")
    print(path, len(raw), "bytes", digest)


if __name__ == "__main__":
    main()
