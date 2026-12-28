#!/usr/bin/env python3
"""사진을 사이트용으로 줄이고 위치·촬영 정보(EXIF)를 지운다.

사용:  python3 scripts/prepare-photos.py 원본폴더 [저장폴더]
  (저장폴더 기본값: public/images/album)
- 긴 변 1600px 이하, JPEG 품질 82, 파일 이름은 영문 소문자·숫자·하이픈으로 바뀐다.
  (한글 이름은 지워지므로, 가능하면 원본 파일 이름을 미리 영문으로 지어 두면 구분하기 쉽다.)
- 휴대폰 사진의 회전 정보는 반영하고, GPS 등 나머지 EXIF 는 모두 지운다.
- 원본은 건드리지 않는다. 필요: pip install pillow
"""
import os
import re
import sys
import unicodedata

from PIL import Image, ImageOps

if len(sys.argv) < 2:
    sys.exit(__doc__)
src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..", "public", "images", "album")
os.makedirs(dst, exist_ok=True)
MAXPX = 1600

for name in sorted(os.listdir(src)):
    stem, ext = os.path.splitext(name)
    if ext.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".heic"):
        continue
    base = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode().lower()).strip("-")
    if not base or base.isdigit():
        base = "photo-" + base if base else "photo"
    out, i = os.path.join(dst, base + ".jpg"), 2
    while os.path.exists(out):
        out, i = os.path.join(dst, f"{base}-{i}.jpg"), i + 1
    try:
        im = ImageOps.exif_transpose(Image.open(os.path.join(src, name)))
    except Exception as e:
        print("건너뜀:", name, "-", e)
        continue
    im = im.convert("RGB")
    im.thumbnail((MAXPX, MAXPX))
    im.save(out, "JPEG", quality=82, optimize=True)  # exif 를 넘기지 않으므로 메타데이터는 남지 않는다
    print(f"{name} -> {os.path.basename(out)} ({im.width}x{im.height}, {os.path.getsize(out)//1024} KB)")
