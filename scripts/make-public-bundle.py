#!/usr/bin/env python3
"""공개 저장소(GitHub)에 올릴 폴더를 따로 만든다.

  python3 scripts/make-public-bundle.py ../nanospec

공개 저장소에는 소스 파일이 그대로 보이므로, 책임자가 확인하지 않은 구성원(confirmed: true 가 아닌 사람),
엑셀 입력표, 내부 메모(RULES.md), 설치 폴더는 빼고 복사한다.
빠진 구성원을 가리키는 논문의 lab_authors 항목도 함께 정리한다. (화면에는 영향 없음)
"""
import os, re, shutil, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "..", "nanospec"))
if os.path.exists(out):
    sys.exit(f"이미 있습니다: {out}  (다른 이름을 쓰거나 먼저 지우세요)")
SKIP = {"node_modules", "dist", ".astro", ".git", "RULES.md", "연구실-자료-입력표.xlsx", "private"}
shutil.copytree(ROOT, out, ignore=lambda d, names: [n for n in names if n in SKIP or n == ".DS_Store"])

removed = []
pdir = os.path.join(out, "content", "people")
for f in sorted(os.listdir(pdir)):
    if f.endswith(".yaml") and not re.search(r"^confirmed:\s*true", open(os.path.join(pdir, f), encoding="utf-8").read(), re.M):
        os.remove(os.path.join(pdir, f)); removed.append(f[:-5])

fixed = 0
bdir = os.path.join(out, "content", "publications")
for f in os.listdir(bdir):
    p = os.path.join(bdir, f)
    s = open(p, encoding="utf-8").read()
    t = s
    for pid in removed:
        t = re.sub(rf"^(\s*)- {re.escape(pid)}\n", "", t, flags=re.M)
    t = re.sub(r"^lab_authors:\n(?=\S)", "", t, flags=re.M) if re.search(r"^lab_authors:\n(?![\s-])", t, re.M) else t
    if t != s:
        open(p, "w", encoding="utf-8").write(t); fixed += 1
print(f"공개용 폴더: {out}\n  뺀 구성원 {len(removed)}명, 정리한 논문 {fixed}편")
