#!/usr/bin/env python3
import hashlib
import io
import os
import re
import sys
import time
from collections import deque

import mss
import numpy as np
import requests
from PIL import Image, ImageDraw
from paddleocr import PaddleOCR


WEBHOOK_URL = os.environ.get("SIXSEVEN_WEBHOOK_URL", "")
INTERVAL = float(os.environ.get("SIXSEVEN_INTERVAL", "2.0"))
MONITOR = int(os.environ.get("SIXSEVEN_MONITOR", "1"))
LANG = os.environ.get("SIXSEVEN_OCR_LANG", "en")
DEDUPE_SECONDS = 60.0

# 67, 6-7, "6 7", etc., but not 1967, 67th, ID-67-...
NUMBER = re.compile(r"(?<!\d)6[\s,\-–—]{0,3}7(?!\d)")
WORDS = re.compile(r"\bsix[\s\-]*seven\b", re.IGNORECASE)


def capture(sct, mon):
    shot = sct.grab(mon)
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


def ocr(engine, img):
    out = engine.predict(np.array(img))
    if not out:
        return []
    page = out[0]
    return list(zip(page["rec_texts"], page["rec_polys"]))


def find_hits(lines):
    hits = []
    for text, quad in lines:
        for pat in (NUMBER, WORDS):
            for m in pat.finditer(text):
                hits.append((m.group(), quad))
    return hits


def draw_boxes(img, hits):
    d = ImageDraw.Draw(img)
    for _, quad in hits:
        xs = [p[0] for p in quad]
        ys = [p[1] for p in quad]
        d.rectangle(
            [min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6],
            outline=(255, 40, 40),
            width=4,
        )
    return img


def signature(hits, size):
    # Bucket position to ~5% of the screen so a tiny scroll
    # doesn't count as a brand new sighting.
    w, h = size
    keys = []
    for match, quad in hits:
        cx = sum(p[0] for p in quad) / 4 / w
        cy = sum(p[1] for p in quad) / 4 / h
        keys.append(f"{match.lower()}@{round(cx * 20)},{round(cy * 20)}")
    return hashlib.md5("|".join(sorted(keys)).encode()).hexdigest()


def post(img, hits):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    matches = ", ".join(sorted({m for m, _ in hits}))
    r = requests.post(
        WEBHOOK_URL,
        data={"content": f"got one ({len(hits)}x): `{matches}`"},
        files={"file": ("sixseven.png", buf, "image/png")},
        timeout=15,
    )
    r.raise_for_status()


def main():
    if not WEBHOOK_URL:
        print("SIXSEVEN_WEBHOOK_URL is not set.", file=sys.stderr)
        sys.exit(1)

    print("loading PaddleOCR...")
    engine = PaddleOCR(
        lang=LANG,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )

    seen = deque()
    with mss.mss() as sct:
        mon = sct.monitors[MONITOR]
        print(f"watching {mon['width']}x{mon['height']} every {INTERVAL}s")
        while True:
            try:
                img = capture(sct, mon)
                hits = find_hits(ocr(engine, img))
                if hits:
                    sig = signature(hits, img.size)
                    now = time.time()
                    while seen and now - seen[0][0] > DEDUPE_SECONDS:
                        seen.popleft()
                    if not any(s == sig for _, s in seen):
                        seen.append((now, sig))
                        post(draw_boxes(img.copy(), hits), hits)
                        print(f"hit: {', '.join(m for m, _ in hits)}")
            except KeyboardInterrupt:
                print()
                return
            except Exception as e:
                print(f"err: {e}", file=sys.stderr)
            time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
