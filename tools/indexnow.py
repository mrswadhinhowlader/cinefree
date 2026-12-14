"""Tells Bing, Yandex and the other IndexNow engines about every page in sitemap.xml.

Usage: python3 tools/indexnow.py [--dry-run]
The site root must hold a <key>.txt file whose content is the key itself.
"""

import glob
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
]


def find_key():
    for name in sorted(glob.glob(os.path.join(ROOT, "*.txt"))):
        base = os.path.basename(name)
        if base == "robots.txt":
            continue
        key = open(name, encoding="utf-8").read().strip()
        if re.fullmatch(r"[a-f0-9]{32}", key) and base == key + ".txt":
            return key
    raise SystemExit("no IndexNow key file found at the site root")


def main():
    key = find_key()
    xml = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    host = re.search(r"<loc>(https?://[^/]+)/", xml).group(1)
    urls = re.findall(r"<loc>(.*?)</loc>", xml)
    body = {
        "host": host.split("//")[1],
        "key": key,
        "keyLocation": f"{host}/{key}.txt",
        "urlList": urls,
    }
    payload = json.dumps(body).encode()

    print(f"host {body['host']} | key {key} | {len(urls)} urls")
    if "--dry-run" in sys.argv:
        return

    failed = 0
    for url in ENDPOINTS:
        req = urllib.request.Request(
            url, data=payload, method="POST",
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                print(f"{url} -> {res.status}")
        except Exception as err:  # keep going: one engine may be slow
            print(f"{url} -> {err}")
            failed += 1
    if failed == len(ENDPOINTS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
