#!/usr/bin/env python3
"""채운 엑셀 입력표를 content/ 파일로 바꾼다.

사용:
  python3 scripts/import-xlsx.py 입력표.xlsx --dry-run   # 무엇이 바뀌는지만 보여 줌 (파일은 안 바뀜)
  python3 scripts/import-xlsx.py 입력표.xlsx             # 실제 반영
반영한 뒤에는  npm run check  로 내용 검사를 돌린다.

원칙
- 시트에 있는 행만 만들거나 고친다. 시트에서 지운 행의 파일은 지우지 않는다. (경고만)
- 오류가 하나라도 있으면 아무것도 쓰지 않는다.
- 공개 확인이 Y 가 아닌 구성원은 사이트에 안 나오고, 사진 공개 동의가 Y 가 아니면 사진은 반영하지 않는다.
"""
import argparse
import json
import os
import re
import sys

from openpyxl import load_workbook

from xlsx_common import *

ap = argparse.ArgumentParser()
ap.add_argument("xlsx")
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

wb = load_workbook(args.xlsx, data_only=True)
errs, warns, plan = [], [], []  # plan: (path, text, 상태 라벨, 종류)


def rows_of(name, cols):
    """시트 → [(행 번호, {키: 값})]. 머리글 이름으로 열을 찾는다."""
    if name not in wb.sheetnames:
        warns.append(f"'{name}' 시트가 없어 건너뜁니다.")
        return []
    ws = wb[name]
    head = {str(c.value).strip(): i for i, c in enumerate(ws[1]) if c.value is not None}
    idx = {}
    for key, title, _ in cols:
        if title in head:
            idx[key] = head[title]
        else:
            warns.append(f"'{name}' 시트에 '{title}' 열이 없습니다.")
    out = []
    for rn, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        rec = {k: (row[i] if i < len(row) else None) for k, i in idx.items()}
        if all(s(v) == "" for v in rec.values()):
            continue
        out.append((rn, rec))
    return out


def is_example(v):
    return s(v).startswith("예시")


def add_plan(path, text, kind):
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    plan.append((path, text, kind, old))


def same(a, b):
    """파일 내용이 의미상 같은지 (빈 값·키 순서 무시)."""
    try:
        if a.startswith("---"):
            fa, ba = load_md_text(a)
            fb, bb = load_md_text(b)
            return prune(fa) == prune(fb) and ba == bb
        return prune(yaml.safe_load(a)) == prune(yaml.safe_load(b))
    except Exception:
        return a == b


def load_md_text(raw):
    parts = raw.split("---\n", 2)
    return (yaml.safe_load(parts[1]) or {}), parts[2].strip("\n")


PEOPLE_ORDER = ["name", "name_en", "role", "confirmed", "title", "title_en", "alumni_role", "outcome", "current_affiliation", "current_affiliation_en", "sample", "start", "end",
                "research", "research_en", "email", "photo", "github", "aliases", "education", "note"]


# =============== 구성원 ===============
def do_people():
    seen = set()
    for rn, r in rows_of(S_PEOPLE, PEOPLE_COLS):
        if is_example(r["id"]):
            continue
        tag = f"{S_PEOPLE} {rn}행"
        name_en = s(r["name_en"])
        if not name_en:
            errs.append(f"{tag}: 영문 이름이 없습니다.")
            continue
        pid = s(r["id"]) or slug(name_en)
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", pid):
            errs.append(f"{tag}: 파일 id '{pid}' 는 영문 소문자·숫자·하이픈만 쓸 수 있습니다.")
            continue
        if pid in seen:
            errs.append(f"{tag}: 파일 id '{pid}' 가 중복입니다.")
            continue
        seen.add(pid)
        path = C("people", pid + ".yaml")
        d = load_yaml(path) if os.path.exists(path) else {}

        def setv(k, v):
            if v in ("", None, []):
                d.pop(k, None)
            else:
                d[k] = v

        role_txt = s(r["role"])
        role = ROLE_FROM_KO.get(role_txt) or (role_txt if role_txt in ROLE_KO else None)
        if not role:
            errs.append(f"{tag}({name_en}): 현재 역할을 목록에서 골라 주세요. (입력값: '{role_txt}')")
            continue
        d["name_en"], d["role"] = name_en, role
        d["confirmed"] = s(r["confirmed"]).upper() == "Y"
        setv("name", s(r["name"]))
        setv("title", s(r["title"]))
        setv("title_en", s(r["title_en"]))
        setv("start", month(r["start"]))
        setv("end", month(r["end"]))
        setv("research", s(r["research"]))
        setv("research_en", s(r["research_en"]))
        setv("email", s(r["email"]))
        setv("aliases", split_list(s(r["aliases"]), ";\n"))
        setv("note", s(r["note"]))
        setv("current_affiliation", s(r["affil"]))
        setv("current_affiliation_en", s(r["affil_en"]))
        if s(r["sample"]).upper() == "Y":
            d["sample"] = True
        else:
            d.pop("sample", None)
        # 사진: 공개 동의가 Y 일 때만
        photo = s(r["photo"])
        if photo and s(r["consent"]).upper() != "Y":
            warns.append(f"{tag}({name_en}): 사진 공개 동의가 Y 가 아니라 사진을 반영하지 않았습니다.")
            photo = ""
        if photo and not os.path.exists(os.path.join(ROOT, "public", "images", "people", photo)):
            warns.append(f"{tag}({name_en}): public/images/people/{photo} 파일이 아직 없습니다.")
        setv("photo", photo)
        # 동문
        if role == "alumni":
            ar_txt = s(r["alumni_role"])
            ar = ALUMNI_ROLE_FROM_KO.get(ar_txt) or (ar_txt if ar_txt in ALUMNI_ROLE_KO else None)
            if not ar:
                errs.append(f"{tag}({name_en}): 동문은 '떠날 때 역할'이 필요합니다.")
                continue
            d["alumni_role"] = ar
            oc_txt = s(r["outcome"])
            oc = OUTCOME_FROM_KO.get(oc_txt) or (oc_txt if oc_txt in OUTCOME_KO else None)
            if oc:
                d["outcome"] = oc
            else:
                d.pop("outcome", None)
        else:
            d.pop("alumni_role", None)
            d.pop("outcome", None)
        # 학위 (이 연구실에서 받은 학위만)
        degree = s(r["degree"])
        rest = (d.get("education") or [])[1:]
        if degree:
            ed = prune({"degree": degree, "school": s(r["school"]) or "Kangwon National University",
                        "period": s(r["period"]), "note": s(r["thesis"])})
            d["education"] = [ed] + rest
        elif not rest:
            d.pop("education", None)
        ordered = {k: d[k] for k in PEOPLE_ORDER if k in d}
        ordered.update({k: v for k, v in d.items() if k not in ordered})
        add_plan(path, dump_yaml_text(ordered), S_PEOPLE)


# =============== 논문 확인 (기존 논문 고치기) ===============
def parse_authors(text):
    """'M. Kim†; S. Lee*; H. Chang†*' → (이름 목록, 교신저자, 공동 1저자). * 교신저자, † 또는 # 공동 1저자."""
    names, corr, cofirst = [], [], []
    for raw in split_list(text, ";\n"):
        n = raw.strip()
        star = dag = False
        while n and n[-1] in "*†#‡":
            star |= n[-1] == "*"
            dag |= n[-1] in "†#‡"
            n = n[:-1].strip()
        names.append(n)
        if star:
            corr.append(n)
        if dag:
            cofirst.append(n)
    return names, corr, cofirst


def do_pubfix():
    for rn, r in rows_of(S_PUBFIX, PUBFIX_COLS):
        pid = s(r["id"])
        tag = f"{S_PUBFIX} {rn}행"
        path = C("publications", pid + ".yaml")
        if not os.path.exists(path):
            errs.append(f"{tag}: 파일 id '{pid}' 에 해당하는 논문이 없습니다.")
            continue
        d = load_yaml(path)
        new_authors = s(r["authors"])
        if new_authors:
            names, corr, cofirst = parse_authors(new_authors)
            extra = [n.rstrip("*").strip() for n in split_list(s(r["corresponding"]), ";\n")]
            corr = list(dict.fromkeys(corr + extra))
            missing = [c for c in corr if c not in names]
            if missing:
                warns.append(f"{tag}: 교신저자 {missing} 가 저자 목록에 없습니다.")
            d["authors"] = names
            # 저자 칸을 쓰면 교신·공동 1저자 표시는 적은 그대로 바뀐다 (표시가 없으면 없음)
            if corr:
                d["corresponding"] = corr
            else:
                d.pop("corresponding", None)
            if cofirst:
                d["co_first"] = cofirst
            else:
                d.pop("co_first", None)
            d.pop("authors_truncated", None)
            d.pop("authors_pending", None)
            d["sources"] = list(dict.fromkeys(d.get("sources", []) + ["manual"]))
        elif s(r["corresponding"]):
            corr = [n.rstrip("*").strip() for n in split_list(s(r["corresponding"]), ";\n")]
            missing = [c for c in corr if c not in d.get("authors", [])]
            if missing:
                warns.append(f"{tag}: 교신저자 {missing} 가 현재 저자 목록에 없습니다.")
            d["corresponding"] = corr
        doi = s(r["doi"])
        if doi:
            doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi, flags=re.I)
            if not re.match(r"^10\.\d{4,9}/\S+$", doi):
                errs.append(f"{tag}: DOI 형식이 올바르지 않습니다 ('{doi}').")
                continue
            d["doi"] = doi
        if s(r["new_title"]):
            d["title"] = s(r["new_title"])
        if s(r["done"]).upper() == "Y":
            d.pop("notes", None)
            d.pop("authors_truncated", None)
        add_plan(path, dump_yaml_text(d), S_PUBFIX)


# =============== 논문 추가 ===============
def do_pubadd():
    taken = {os.path.basename(p)[:-5] for p in os.listdir(C("publications")) if p.endswith(".yaml")} \
        if os.path.isdir(C("publications")) else set()
    taken |= {os.path.basename(p)[:-5] for p, *_ in plan if "publications" in p}
    for rn, r in rows_of(S_PUBADD, PUBADD_COLS):
        if is_example(r["year"]):
            continue
        tag = f"{S_PUBADD} {rn}행"
        try:
            year = int(s(r["year"]))
        except ValueError:
            errs.append(f"{tag}: 연도가 숫자가 아닙니다 ('{s(r['year'])}').")
            continue
        typ_txt = s(r["type"]) or "학술지"
        typ = TYPE_FROM_KO.get(typ_txt) or (typ_txt if typ_txt in TYPE_KO else None)
        if not typ:
            errs.append(f"{tag}: 유형을 목록에서 골라 주세요. ('{typ_txt}')")
            continue
        title, venue = s(r["title"]), s(r["venue"])
        names, corr, cofirst = parse_authors(s(r["authors"]))
        if not title or not venue or not names:
            errs.append(f"{tag}: 제목, 저자, 학술지/책 이름은 필수입니다.")
            continue
        d = {"type": typ, "year": year, "title": title, "authors": names}
        if corr:
            d["corresponding"] = corr
        if cofirst:
            d["co_first"] = cofirst
        d["venue"] = venue
        for k in ("volume", "issue", "pages"):
            if s(r[k]):
                d[k] = s(r[k])
        doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s(r["doi"]), flags=re.I)
        if doi:
            if not re.match(r"^10\.\d{4,9}/\S+$", doi):
                errs.append(f"{tag}: DOI 형식이 올바르지 않습니다 ('{doi}').")
                continue
            d["doi"] = doi
        labs = split_list(s(r["lab_authors"]), ";,\n")
        if labs:
            d["lab_authors"] = labs
        d["sources"] = ["manual"]
        if s(r["note"]):
            d["notes"] = s(r["note"])
        base = make_pub_id(year, names, title)
        pid, i = base, 2
        while pid in taken:
            pid, i = f"{base}-{i}", i + 1
        taken.add(pid)
        add_plan(C("publications", pid + ".yaml"), dump_yaml_text(d), S_PUBADD)


# =============== 장비 ===============
def do_equip():
    items = []
    for rn, r in rows_of(S_EQUIP, EQUIP_COLS):
        if not (s(r["name_ko"]) or s(r["name_en"])):
            continue
        if not (s(r["name_ko"]) and s(r["name_en"])):
            warns.append(f"{S_EQUIP} {rn}행: 한글/영문 이름 중 하나가 비어 있어 다른 언어에서 그 이름이 그대로 나옵니다.")
        d = {"name_ko": s(r["name_ko"]) or s(r["name_en"]), "name_en": s(r["name_en"]) or s(r["name_ko"]),
             "spec": s(r["spec"])}
        if s(r["photo"]):
            d["photo"] = s(r["photo"])
            if not os.path.exists(os.path.join(ROOT, "public", "images", "facilities", d["photo"])):
                warns.append(f"{S_EQUIP} {rn}행: public/images/facilities/{d['photo']} 파일이 아직 없습니다.")
        if s(r["note"]):
            d["note"] = s(r["note"])
        items.append(d)
    if items:
        add_plan(C("facilities.yaml"), "# 연구 장비 (엑셀 '장비' 시트 기준). 사진은 public/images/facilities/ 에 넣고 photo 에 파일 이름을 적는다.\n" + dump_yaml_text(items), S_EQUIP)


# =============== 소식 ===============
def do_news():
    existing = {}
    for f in os.listdir(C("news")):
        if f.endswith(".md"):
            fm, _ = load_md(C("news", f))
            existing[(str(fm.get("date"))[:10], fm.get("title"))] = f[:-3]
    used = set()
    for rn, r in rows_of(S_NEWS, NEWS_COLS):
        tag = f"{S_NEWS} {rn}행"
        date, title = day(r["date"]), s(r["title"])
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not title:
            errs.append(f"{tag}: 날짜(YYYY-MM-DD)와 제목은 필수입니다. (날짜: '{date}')")
            continue
        fid = s(r["id"]) or existing.get((date, title)) or f"{date}-{slug(s(r['title_en']))[:40] or 'news'}".rstrip("-")
        if fid in used:
            errs.append(f"{tag}: 파일 id '{fid}' 가 중복입니다. 같은 날 소식은 파일 id 를 다르게 적어 주세요.")
            continue
        used.add(fid)
        fm = {"date": date, "title": title}
        if s(r["title_en"]):
            fm["title_en"] = s(r["title_en"])
        if s(r["pinned"]).upper() == "Y":
            fm["pinned"] = True
            if s(r["detail"]):
                fm["detail"] = s(r["detail"])
            if s(r["detail_en"]):
                fm["detail_en"] = s(r["detail_en"])
        add_plan(C("news", fid + ".md"), md_text(fm, s(r["body"])), S_NEWS)


# =============== 연구 주제 ===============
def do_research():
    for rn, r in rows_of(S_RESEARCH, RESEARCH_COLS):
        tag = f"{S_RESEARCH} {rn}행"
        fid = s(r["id"])
        if not fid or not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", fid):
            errs.append(f"{tag}: 파일 id(영문 소문자·숫자·하이픈)가 필요합니다. ('{fid}')")
            continue
        area_txt = s(r["area"])
        area = AREA_FROM_KO.get(area_txt) or (area_txt if area_txt in AREA_KO else None)
        if not area:
            errs.append(f"{tag}: 분야를 목록에서 골라 주세요. ('{area_txt}')")
            continue
        miss = [k for k in ("title", "title_en", "summary", "summary_en") if not s(r[k])]
        if miss:
            errs.append(f"{tag}: 제목·요약(한국어/영어)은 모두 필요합니다. 비어 있음: {miss}")
            continue
        try:
            order = int(float(s(r["order"]) or 100))
        except ValueError:
            errs.append(f"{tag}: 순서는 숫자여야 합니다.")
            continue
        path = C("research", fid + ".md")
        body = load_md(path)[1] if os.path.exists(path) else ""
        fm = {"title": s(r["title"]), "title_en": s(r["title_en"]), "summary": s(r["summary"]),
              "summary_en": s(r["summary_en"]), "area": area, "order": order}
        if s(r["image"]):
            fm["image"] = s(r["image"])
        add_plan(path, md_text(fm, body), S_RESEARCH)


# =============== 사이트 설정 / 관련 링크 / 사진 띠 ===============
def valid_url(u):
    return bool(re.match(r"^https://[^\s]+$", u))


def do_settings():
    path = C("site.yaml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    cur = yaml.safe_load(text)
    changed = False
    for rn, r in rows_of(S_SETTINGS, SETTINGS_COLS):
        key = s(r["key"])
        spec = {k: kind for k, _, kind in SETTINGS}
        if key not in spec:
            continue
        raw = s(r["value"])
        tag = f"{S_SETTINGS} {rn}행({key})"
        if spec[key] == "bool":
            new = raw.upper() == "Y"
            lit = "true" if new else "false"
        else:
            new = raw
            if key in ("scholar_url", "calendar_embed_url", ) and new and not valid_url(new):
                errs.append(f"{tag}: 주소는 https:// 로 시작해야 합니다.")
                continue
            if key == "calendar_embed_url" and new and not new.startswith("https://calendar.google.com/"):
                errs.append(f"{tag}: 구글 캘린더 퍼가기 주소(https://calendar.google.com/...)만 쓸 수 있습니다.")
                continue
            if key in ("name", "email") and not new:
                errs.append(f"{tag}: 비워 둘 수 없습니다.")
                continue
            lit = json.dumps(new, ensure_ascii=False)
        if (cur.get(key) or ("" if spec[key] != "bool" else False)) == new:
            continue
        line = f"{key}: {lit}"
        pat = re.compile(r"^" + re.escape(key) + r":.*$", re.M)
        text = pat.sub(lambda m: line, text, count=1) if pat.search(text) else text.rstrip("\n") + "\n" + line + "\n"
        changed = True
    if changed:
        add_plan(path, text, S_SETTINGS)


def do_links():
    items = []
    for rn, r in rows_of(S_LINKS, LINKS_COLS):
        if not (s(r["name_ko"]) or s(r["name_en"]) or s(r["url"])):
            continue
        tag = f"{S_LINKS} {rn}행"
        if not valid_url(s(r["url"])):
            errs.append(f"{tag}: 주소는 https:// 로 시작해야 합니다. ('{s(r['url'])}')")
            continue
        if not (s(r["name_ko"]) or s(r["name_en"])):
            errs.append(f"{tag}: 이름이 필요합니다.")
            continue
        items.append(prune({"name_ko": s(r["name_ko"]) or s(r["name_en"]), "name_en": s(r["name_en"]), "url": s(r["url"])}))
    head = "# 관련 링크 (푸터와 연락처 페이지에 나온다). 엑셀 '관련 링크' 시트로도 고칠 수 있다.\n"
    add_plan(C("links.yaml"), head + (dump_yaml_text(items) if items else "[]\n"), S_LINKS)


def do_album():
    albums, by_title, ids = [], {}, set()
    for rn, r in rows_of(S_ALBUMS, ALBUMS_COLS):
        if is_example(r["id"]) or not (s(r["title_ko"]) or s(r["title_en"])):
            continue
        tag = f"{S_ALBUMS} {rn}행"
        title_ko, title_en = s(r["title_ko"]), s(r["title_en"])
        aid = s(r["id"]) or slug(title_en) or f"album-{len(albums) + 1}"
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", aid):
            errs.append(f"{tag}: 앨범 id '{aid}' 는 영문 소문자·숫자·하이픈만 쓸 수 있습니다.")
            continue
        if aid in ids:
            errs.append(f"{tag}: 앨범 id '{aid}' 가 중복입니다.")
            continue
        ids.add(aid)
        albums.append(prune({"id": aid, "title_ko": title_ko or title_en, "title_en": title_en}))
        by_title[title_ko or title_en] = aid
    photos = []
    for rn, r in rows_of(S_PHOTOS, PHOTOS_COLS):
        if is_example(r["photo"]) or not s(r["photo"]):
            continue
        tag = f"{S_PHOTOS} {rn}행"
        photo = s(r["photo"])
        if s(r["consent"]).upper() not in ("Y", "해당없음"):
            warns.append(f"{tag}: 공개 동의가 확인되지 않아 '{photo}' 를 앨범에 넣지 않았습니다. (얼굴이 없는 사진이면 '해당없음')")
            continue
        al = s(r["album"])
        if al and al not in by_title:
            errs.append(f"{tag}: 앨범 '{al}' 이 '{S_ALBUMS}' 시트에 없습니다.")
            continue
        d = day(r["date"])
        if d and not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            errs.append(f"{tag}: 날짜는 YYYY-MM-DD 형식으로 적어 주세요. ('{d}')")
            continue
        if not os.path.exists(os.path.join(ROOT, "public", "images", "album", photo)):
            warns.append(f"{tag}: public/images/album/{photo} 파일이 아직 없습니다. (없는 채로 반영하면 npm run check 가 막습니다)")
        photos.append(prune({"photo": photo, "album": by_title.get(al, ""), "date": d, "caption_ko": s(r["caption_ko"]),
                             "caption_en": s(r["caption_en"]), "home": s(r["home"]).upper() == "Y"}))
    if any(p.get("home") for p in photos) is False and photos:
        warns.append("첫 페이지에 표시(Y)로 고른 사진이 없어 홈에는 사진 띠가 나오지 않습니다.")
    head = open(C("album.yaml"), encoding="utf-8").read().split("\nalbums:")[0] + "\n"
    add_plan(C("album.yaml"), head + dump_yaml_text({"albums": albums, "photos": photos}), S_PHOTOS)


do_people()
do_pubfix()
do_pubadd()
do_equip()
do_news()
do_research()
if S_SETTINGS in wb.sheetnames: do_settings()
if S_LINKS in wb.sheetnames: do_links()
if S_ALBUMS in wb.sheetnames or S_PHOTOS in wb.sheetnames: do_album()

# ---------- 결과 ----------
count = {}
for path, text, kind, old in plan:
    status = "새로 만듦" if old is None else ("그대로" if same(text, old) else "바뀜")
    count.setdefault(kind, {}).setdefault(status, []).append(os.path.relpath(path, ROOT))
for kind, d in count.items():
    print(f"[{kind}] " + ", ".join(f"{k} {len(v)}" for k, v in d.items()))
    for k in ("새로 만듦", "바뀜"):
        for p in d.get(k, []):
            print(f"   {k}: {p}")
for w in warns:
    print("⚠", w)
if errs:
    print("\n✖ 오류가 있어 아무것도 쓰지 않았습니다:")
    for e in errs:
        print("  -", e)
    sys.exit(1)
if args.dry_run:
    print("\n(--dry-run) 파일은 바뀌지 않았습니다.")
    sys.exit(0)
n = 0
for path, text, kind, old in plan:
    if old is None or not same(text, old):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        n += 1
print(f"\n✔ {n}개 파일을 반영했습니다. 이어서  npm run check  를 실행하세요.")
