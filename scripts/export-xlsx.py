#!/usr/bin/env python3
"""현재 content/ 내용을 엑셀 입력표로 내보낸다.

사용:  python3 scripts/export-xlsx.py [저장할 파일.xlsx]
  (기본: 연구실-자료-입력표.xlsx)

채워서 돌려받은 파일은  python3 scripts/import-xlsx.py 파일.xlsx --dry-run  으로 먼저 확인한 뒤 반영한다.
"""
import glob
import os
import sys

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from xlsx_common import *

FONT = "Arial"
NAVY = "1B2A5E"
f_head = Font(name=FONT, bold=True, color="FFFFFF", size=10)
f_body = Font(name=FONT, size=10)
f_ref = Font(name=FONT, size=10, color="5F6B7D")
f_ex = Font(name=FONT, size=10, italic=True, color="7A7A7A")
fill_head = PatternFill("solid", fgColor=NAVY)
fill_in = PatternFill("solid", fgColor="FFF9DB")   # 입력칸
fill_ref = PatternFill("solid", fgColor="E9ECF1")  # 참고칸
fill_ex = PatternFill("solid", fgColor="F3F3F3")
thin = Side(style="thin", color="D5DAE3")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "연구실-자료-입력표.xlsx")
wb = Workbook()


def table(ws, cols, rows, ref=(), text=(), valid=None, example=None, spare=25, wrap=()):
    """머리글 + 내용 + 빈 입력칸. rows 는 {키: 값} 목록."""
    for ci, (_, head, width) in enumerate(cols, 1):
        c = ws.cell(row=1, column=ci, value=head)
        c.font, c.fill, c.border = f_head, fill_head, border
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(ci)].width = width
    ws.row_dimensions[1].height = 34
    ws.freeze_panes = "A2"
    keys = [k for k, _, _ in cols]
    allrows = ([example] if example else []) + rows
    last = len(allrows) + 1 + spare
    for ri in range(2, last + 1):
        data = allrows[ri - 2] if ri - 2 < len(allrows) else None
        is_ex = bool(example) and ri == 2
        for ci, k in enumerate(keys, 1):
            c = ws.cell(row=ri, column=ci)
            if data is not None:
                v = data.get(k, "")
                c.value = v if v != "" else None
            c.border = border
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if k in text:
                c.number_format = "@"
            if is_ex:
                c.font, c.fill = f_ex, fill_ex
            elif k in ref:
                c.font, c.fill = f_ref, fill_ref
            else:
                c.font, c.fill = f_body, fill_in
    for k, items in (valid or {}).items():
        col = get_column_letter(keys.index(k) + 1)
        dv = DataValidation(type="list", formula1='"' + ",".join(items) + '"', allow_blank=True)
        dv.error, dv.errorTitle = "목록에서 골라 주세요.", "입력 오류"
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{last}")
    return ws


# ============ 안내 ============
ws = wb.active
ws.title = S_GUIDE
ws.sheet_view.showGridLines = False
ws.column_dimensions["A"].width = 3
ws.column_dimensions["B"].width = 26
ws.column_dimensions["C"].width = 100
lines = [
    ("title", "Nanospectroscopy Lab 홈페이지 자료 입력표", ""),
    ("gap", "", ""),
    ("h", "사용 방법", ""),
    ("kv", "1", "노란 칸에 입력하거나 고칩니다. 회색 칸은 참고용이라 바꿔도 반영되지 않습니다."),
    ("kv", "2", "모르는 칸은 비워 두세요. 추측해서 쓰지 않습니다. (이름, 역할, 졸업 여부 등)"),
    ("kv", "3", "다 쓰면 이 파일을 Claude 채팅에 올려 주세요. 사이트 파일로 바꾸고 내용 검사까지 돌립니다."),
    ("kv", "4", "직접 반영하려면: python3 scripts/import-xlsx.py 파일.xlsx --dry-run (미리 보기) → 같은 명령에서 --dry-run 을 빼고 실행"),
    ("kv", "5", "'예시'로 시작하는 행은 형식을 보여 주는 줄이라 반영되지 않습니다. 지우거나 그대로 두어도 됩니다."),
    ("gap", "", ""),
    ("h", "시트 설명", ""),
    ("kv", S_PEOPLE, "현재 구성원과 동문 명단. 공개 확인이 Y 인 사람만 사이트에 나옵니다. 현재 구성원은 직위·사진·이름·연구 주제, 동문은 이름·당시 직위·현재 소속(생략 가능)이 나옵니다. '예시 자리'가 Y 인 행(sample-…)은 화면 구성을 보여 주는 가짜 자료이니, 실제 사람으로 바꾸고 N 으로 고치거나 공개 확인을 N 으로 하세요. 지금 들어 있는 실제 사람은 CV(2023-08)와 옛 사이트에서 가져온 것이라 확인이 필요합니다."),
    ("kv", S_PUBFIX, "이미 등록된 논문 중 확인할 것(저자 목록 잘림, DOI 없음 등). 전체 저자·교신저자·DOI 를 채우면 그 논문 파일이 고쳐집니다."),
    ("kv", S_PUBADD, "새 논문 추가. 한 줄이 논문 한 편입니다."),
    ("kv", S_EQUIP, "연구 장비 목록(Lab Tour). 이 시트가 장비 페이지의 기준입니다. 장비 사진은 여기에 파일명을 적고 public/images/facilities/ 에 넣습니다."),
    ("kv", S_NEWS, "소식. 날짜와 제목이 필수입니다. 상단 고정이 Y 인 소식은 소식 페이지 맨 위 공지 상자(안내문 포함)와 홈 소식 맨 앞에 나옵니다. 채용 공지처럼 오래 보여 줄 때 쓰고, 끝나면 N 으로 바꿉니다."),
    ("kv", S_RESEARCH, "연구 주제 문구 검토·수정. 지금 문구는 옛 사이트를 바탕으로 한 초안입니다."),
    ("kv", S_SETTINGS, "연구실 이름, 주소, 연락처, 지도·캘린더 주소. 값 칸만 고칩니다."),
    ("kv", S_LINKS, "푸터와 연락처 페이지의 관련 링크."),
    ("kv", S_ALBUMS, "앨범(묶음) 이름. 앨범 페이지의 필터 버튼이 됩니다."),
    ("kv", S_PHOTOS, "앨범에 올릴 사진. '첫 페이지에 표시'가 Y 인 사진만 홈에 나옵니다(최신순 6장). 사진이 하나도 없으면 앨범 메뉴가 나오지 않습니다. 파일은 public/images/album/ 에 넣습니다."),
    ("kv", S_TODO, "확인할 정보와 모아야 할 자료의 점검표. 반영되지는 않고 진행 상황을 적는 용도입니다."),
    ("gap", "", ""),
    ("h", "입력 규칙", ""),
    ("kv", "날짜", "날짜는 2027-03-02, 연월은 2027-03 형식. (연월 칸은 텍스트 형식이라 엑셀이 날짜로 바꾸지 않습니다)"),
    ("kv", "파일 id", "영문 소문자·숫자·하이픈만. 비워 두면 영문 이름(구성원)이나 날짜+제목(소식)으로 자동 생성됩니다."),
    ("kv", "사진", "구성원은 4:5 세로 사진(예: 600×750), 1MB 이하, 파일명은 영문 소문자·숫자·하이픈(예: minsu-kim.jpg). 사진 공개 동의가 Y 일 때만 사이트에 반영됩니다."),
    ("kv", "저자 표기", "'F. Surname' 형식, 논문에 나온 순서대로 ; 로 구분. 교신저자는 이름 뒤에 * (예: M. Kim; S. Lee; H. Chang*). 책임교수는 H. Chang 으로 통일합니다."),
    ("kv", "공개 확인", "책임자가 확인한 사람만 Y. Y 가 아니면 사이트에 나오지 않습니다."),
    ("gap", "", ""),
    ("h", "색 범례", ""),
    ("in", "노란 칸", "입력·수정하는 칸"),
    ("ref", "회색 칸", "참고용 (바꿔도 반영되지 않음)"),
    ("ex", "예시 행", "형식 예시 (반영되지 않음)"),
]
r = 1
for kind, a, b in lines:
    r += 1
    ca, cb = ws.cell(row=r, column=2, value=a or None), ws.cell(row=r, column=3, value=b or None)
    for c in (ca, cb):
        c.font = Font(name=FONT, size=10)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    if kind == "title":
        ca.font = Font(name=FONT, size=16, bold=True, color=NAVY)
    elif kind == "h":
        ca.font = Font(name=FONT, size=11, bold=True, color=NAVY)
    elif kind == "kv":
        ca.font = Font(name=FONT, size=10, bold=True)
    elif kind == "in":
        ca.fill, ca.font = fill_in, f_body
    elif kind == "ref":
        ca.fill, ca.font = fill_ref, f_ref
    elif kind == "ex":
        ca.fill, ca.font = fill_ex, f_ex

# ============ 구성원 ============
role_order = list(ROLE_KO)
people = []
for f in sorted(glob.glob(C("people", "*.yaml"))):
    pid = os.path.basename(f)[:-5]
    d = load_yaml(f)
    edu = (d.get("education") or [{}])[0]
    people.append({
        "id": pid,
        "confirmed": "Y" if d.get("confirmed") else "N",
        "name": d.get("name", ""), "name_en": d.get("name_en", ""),
        "title": d.get("title", ""), "title_en": d.get("title_en", ""),
        "role": ROLE_KO[d["role"]],
        "start": d.get("start", ""), "end": d.get("end", ""),
        "research": d.get("research", ""), "research_en": d.get("research_en", ""),
        "email": d.get("email", ""),
        "photo": d.get("photo", ""), "consent": "Y" if d.get("photo") else "",
        "aliases": "; ".join(d.get("aliases", [])),
        "alumni_role": ALUMNI_ROLE_KO.get(d.get("alumni_role", ""), ""),
        "outcome": OUTCOME_KO.get(d.get("outcome", ""), ""),
        "affil": d.get("current_affiliation", ""), "affil_en": d.get("current_affiliation_en", ""),
        "sample": "Y" if d.get("sample") else "N",
        "degree": edu.get("degree", ""), "school": edu.get("school", ""),
        "period": edu.get("period", ""), "thesis": edu.get("note", ""),
        "note": d.get("note", ""),
        "_r": role_order.index(d["role"]), "_s": d.get("start") or "9999",
    })
people.sort(key=lambda x: (x["_r"], x["_s"]))
example = {
    "id": "예시 (minsu-kim)", "confirmed": "N", "name": "김민수", "name_en": "Minsu Kim",
    "role": "석사과정", "start": "2027-03",
    "research": "플라즈모닉 나노입자 기반 SERS 센서", "research_en": "SERS sensors based on plasmonic nanoparticles",
    "email": "minsu@kangwon.ac.kr", "photo": "minsu-kim.jpg", "consent": "Y",
    "aliases": "M. Kim; Kim, Minsu", "note": "예시 행입니다. 반영되지 않습니다.",
}
ws = wb.create_sheet(S_PEOPLE)
table(ws, PEOPLE_COLS, people, text=("start", "end", "period", "id", "photo"), example=example, spare=20,
      valid={
          "confirmed": ["Y", "N"], "sample": ["Y", "N"], "consent": ["Y", "N", "미확인"],
          "role": list(ROLE_FROM_KO), "alumni_role": list(ALUMNI_ROLE_FROM_KO),
          "outcome": list(OUTCOME_FROM_KO),
      })
ws.cell(row=1, column=2).comment = Comment("책임자가 확인한 사람만 Y. Y 가 아니면 사이트에 나오지 않습니다.", "Claude")
ws.cell(row=1, column=14).comment = Comment("본인 동의를 받았으면 Y. Y 가 아니면 사진은 사이트에 반영되지 않습니다.", "Claude")

# ============ 논문 확인 ============
# 모든 논문을 나열한다. 저자 표기(* 교신저자, † 공동 1저자)를 고치려면 '전체 저자 입력' 칸에 다시 적으면 된다.
pubs = []
for f in sorted(glob.glob(C("publications", "*.yaml"))):
    pid = os.path.basename(f)[:-5]
    d = load_yaml(f)
    issues = []
    if d.get("authors_truncated"):
        issues.append("저자 목록이 잘렸을 수 있음")
    if not d.get("doi") and d["type"] != "chapter":
        issues.append("DOI 없음")
    if d.get("notes"):
        issues.append(d["notes"])
    corr, cof = d.get("corresponding", []), d.get("co_first", [])
    pubs.append({
        "id": pid, "year": d["year"], "title": d["title"],
        "issues": " / ".join(dict.fromkeys(issues)),
        "current_authors": "; ".join(a + ("†" if a in cof else "") + ("*" if a in corr else "") for a in d["authors"])
                           + (" …" if d.get("authors_truncated") else ""),
        "doi": d.get("doi", ""),
    })
pubs.sort(key=lambda x: (not x["issues"], -x["year"], x["id"]))  # 확인할 것이 있는 논문을 위로
ws = wb.create_sheet(S_PUBFIX)
table(ws, PUBFIX_COLS, pubs, ref=("id", "year", "title", "issues", "current_authors"), text=("doi", "authors"),
      valid={"done": ["Y"]}, spare=0)
for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
    row[7].fill = fill_in  # DOI 칸: 입력 가능
ws.cell(row=1, column=6).comment = Comment(
    "고칠 논문만 쓰세요. 'F. Surname' 형식으로 저자를 순서대로 ; 로 구분합니다. "
    "교신저자는 이름 뒤에 * , 공동 1저자는 † (예: M. Kim†; S. Lee†; H. Chang*). "
    "왼쪽 '현재 등록된 저자'를 복사해서 고치면 편합니다. "
    "이 칸을 쓰면 교신·공동 1저자 표시는 여기에 적은 대로 바뀝니다(표시가 없으면 없음).", "Claude")
ws.cell(row=1, column=10).comment = Comment("Y 로 표시하면 '확인할 것' 메모와 '저자 잘림' 표시가 지워집니다.", "Claude")

# ============ 논문 추가 ============
ex = {
    "year": "예시", "type": "학술지", "title": "Example title of a new paper",
    "authors": "M. Kim; S. Lee; H. Chang*", "venue": "Journal Name", "volume": "10", "issue": "2",
    "pages": "123-130", "doi": "10.1000/example", "lab_authors": "minsu-kim",
    "note": "예시 행입니다. 반영되지 않습니다.",
}
ws = wb.create_sheet(S_PUBADD)
table(ws, PUBADD_COLS, [], example=ex, text=("year", "doi", "volume", "issue", "pages", "authors"),
      valid={"type": list(TYPE_FROM_KO)}, spare=30)

# ============ 장비 ============
eq = [
    {"name_ko": d.get("name_ko", ""), "name_en": d.get("name_en", ""), "spec": d.get("spec", ""),
     "photo": d.get("photo", ""), "note": d.get("note", "")}
    for d in load_yaml(C("facilities.yaml"))
]
ws = wb.create_sheet(S_EQUIP)
table(ws, EQUIP_COLS, eq, text=("spec", "photo"), spare=15)

# ============ 소식 ============
news = []
for f in sorted(glob.glob(C("news", "*.md")), reverse=True):
    fm, body = load_md(f)
    news.append({"id": os.path.basename(f)[:-3], "date": str(fm["date"])[:10], "title": fm.get("title", ""),
                 "title_en": fm.get("title_en", ""), "body": body,
                 "pinned": "Y" if fm.get("pinned") else "N", "detail": fm.get("detail", ""), "detail_en": fm.get("detail_en", "")})
ws = wb.create_sheet(S_NEWS)
table(ws, NEWS_COLS, news, text=("date", "id"), spare=25, valid={"pinned": ["Y", "N"]})

# ============ 연구 주제 ============
res = []
for f in sorted(glob.glob(C("research", "*.md"))):
    fm, _ = load_md(f)
    res.append({"id": os.path.basename(f)[:-3], "area": AREA_KO[fm["area"]], "order": fm.get("order", 100),
                "title": fm["title"], "title_en": fm["title_en"], "summary": fm["summary"],
                "summary_en": fm["summary_en"], "image": fm.get("image", "")})
res.sort(key=lambda x: x["order"])
ws = wb.create_sheet(S_RESEARCH)
table(ws, RESEARCH_COLS, res, text=("id", "image"), valid={"area": list(AREA_FROM_KO)}, spare=6)

# ============ 사이트 설정 ============
site = load_yaml(C("site.yaml"))
rows = []
for k, desc, kind in SETTINGS:
    v = site.get(k, "")
    if kind == "bool":
        v = "Y" if v else "N"
    rows.append({"key": k, "desc": desc, "value": v if v is not None else ""})
ws = wb.create_sheet(S_SETTINGS)
table(ws, SETTINGS_COLS, rows, ref=("key", "desc"), text=("value",), valid={}, spare=0)

# ============ 관련 링크 ============
lk = [{"name_ko": d.get("name_ko", ""), "name_en": d.get("name_en", ""), "url": d.get("url", "")}
      for d in (load_yaml(C("links.yaml")) or [])]
ws = wb.create_sheet(S_LINKS)
table(ws, LINKS_COLS, lk, text=("url",), spare=8)

# ============ 앨범 ============
album = load_yaml(C("album.yaml")) or {}
al = [{"id": d.get("id", ""), "title_ko": d.get("title_ko", ""), "title_en": d.get("title_en", "")} for d in album.get("albums") or []]
ex = {"id": "예시 lab-life", "title_ko": "연구실 생활", "title_en": "Lab life"}
ws = wb.create_sheet(S_ALBUMS)
table(ws, ALBUMS_COLS, al, example=ex, text=("id",), spare=8)

title_by_id = {d.get("id"): d.get("title_ko") or d.get("title_en") for d in album.get("albums") or []}
ph = [{"photo": d.get("photo", ""), "album": title_by_id.get(d.get("album"), ""), "date": str(d.get("date", ""))[:10],
       "caption_ko": d.get("caption_ko", ""), "caption_en": d.get("caption_en", ""),
       "home": "Y" if d.get("home") else "N", "consent": "Y"} for d in album.get("photos") or []]
ex = {"photo": "예시 lab-1.jpg", "album": "연구실 생활", "date": "2027-03-02", "caption_ko": "연구실 전경",
      "caption_en": "Our laboratory", "home": "Y", "consent": "해당없음"}
ws = wb.create_sheet(S_PHOTOS)
table(ws, PHOTOS_COLS, ph, example=ex, text=("photo", "date"), valid={"home": ["Y", "N"], "consent": ["Y", "N", "해당없음"]}, spare=40)
ws.cell(row=1, column=2).comment = Comment("'앨범 목록' 시트에 적은 한국어 이름과 같게 쓰세요. 비워 두면 앨범 구분 없이 '전체'에만 나옵니다.", "Claude")
ws.cell(row=1, column=6).comment = Comment("Y 인 사진만 첫 페이지에 나옵니다. 최신 날짜순으로 최대 6장.", "Claude")

# ============ 수집 체크리스트 ============
T = "확인"
G = "수집"
todo = [
    (T, "현재 구성원 명단", "재학생·연구원의 이름, 과정, 시작 시기. 지금 목록은 CV(2023-08)·옛 사이트 기준", S_PEOPLE),
    (T, "한글 이름·영문 표기", "Eunkyoung/Eungyeong, Hanyoung/Han Young 등 본인이 쓰는 표기 확인", S_PEOPLE),
    (T, "Yunsoo Yeo 합류 시기", "옛 사이트는 2022-12, CV는 2023-02", S_PEOPLE),
    (T, "동문 정보", "학부연구생 졸업생 5명의 졸업·진로, 석박사 졸업생 여부", S_PEOPLE),
    (T, "소속 표기", "과학교육학부(화학교육전공) vs 과학교육학과 — 문서마다 다름", "content/site.yaml"),
    (T, "보직 영문 직함·교육혁신부본부장 기간", "연구부처장, 춘천기획부처장, 앵커사업단 지역문제해결센터장의 영문 직함은 번역입니다. 교육혁신부본부장은 2020.08–2022.02로 되어 있는데 맞는지 확인", "content/pi.yaml"),
    (T, "학부 학위 표기", "옛 사이트 B.A. / CV B.S.", "content/pi.yaml"),
    (T, "논문 저자·교신저자·DOI", "저자 목록이 잘린 논문, 교신저자 표시, 2018년 이전 논문 DOI", S_PUBFIX),
    (T, "논문 제목 표기", "Tyramine-medicated 가 출판본 제목과 같은지", S_PUBFIX),
    (T, "연구 주제 문구", "옛 사이트 기반 초안. 최신 연구 방향과 맞는지, 그래핀 양자점 등 현재 주력 주제 반영", S_RESEARCH),
    (T, "소식 날짜", "ICORS 2022 수상일 등 정확한 날짜", S_NEWS),
    (T, "사이트 주소", "github.io 로 시작할지, 학교 도메인(전산 담당 부서 요청)을 쓸지", "—"),
    (T, "GitHub 계정", "사이트 저장소를 만들 계정과 관리자(처음에는 책임자 한 명)", "—"),
    (G, "교수님 프로필 사진", "세로 4:5 (예: 600×750), 1MB 이하", "public/images/people/"),
    (T, "관련 링크 주소", "옛 구글 사이트에서 가져온 3개 링크가 지금도 맞는지", S_LINKS),
    (T, "구글 캘린더 공개 여부", "홈에 달력을 보일지. 보인다면 공개용 캘린더를 따로 만들어 '퍼가기 주소'를 사이트 설정에 입력", S_SETTINGS),
    (G, "앨범·홈 화면 사진", "연구실 전경·행사·학회 사진 (장비 사진은 '장비' 시트에서 장비별로). 가로 사진 권장, 얼굴이 나오면 공개 동의 확인. scripts/prepare-photos.py 로 크기를 줄이고 위치 정보를 지운 뒤 사용. 옛 사이트 홈의 사진 3장이 무엇인지 확인", S_PHOTOS),
    (G, "구성원 사진", "본인 공개 동의 필요, 4:5 세로, 1MB 이하", S_PEOPLE),
    (G, "장비 사진", "장비별 1장, 가로 4:3 권장. 장비 페이지의 장비 카드에 나옵니다(앨범과 별개). python3 scripts/prepare-photos.py 원본폴더 public/images/facilities 로 크기를 줄여 저장", S_EQUIP),
    (G, "연구 주제별 그림", "주제마다 그래픽 요약 그림 1장. 직접 그린 그림 또는 본인 논문 원본(저작권 확인)", S_RESEARCH),
    (G, "연구실 행사·학회 사진", "소식 페이지용. 얼굴이 나오면 공개 동의 확인", S_NEWS),
    (G, "최신 CV", "현재 CV는 2023-08 기준. 최신본으로 경력·학력·보직 갱신", "content/pi.yaml"),
    (G, "최신 스칼라 목록", "2026-12 CSV 이후 새 논문이 나오면 다시 내보내기", S_PUBADD),
    (G, "연구실 로고", "지금은 SERS 스펙트럼 모양의 임시 로고. 확정하거나 교체", "public/favicon.svg"),
    (G, "구성원 연락처 공개 범위", "이메일을 공개할지 구성원별로 결정", S_PEOPLE),
]
rows = [{"no": i, "kind": k, "item": a, "why": b, "where": c, "status": "미확인"} for i, (k, a, b, c) in enumerate(todo, 1)]
ws = wb.create_sheet(S_TODO)
table(ws, TODO_COLS, rows, ref=("no", "kind", "item", "why", "where"), valid={"status": ["미확인", "확인중", "완료"]}, spare=10)

# 모든 시트 공통: 인쇄 여백 등은 기본값, 안내 시트를 첫 화면으로
wb.active = 0
wb.save(out)
print("saved", out)
print({n: wb[n].max_row - 1 for n in wb.sheetnames})
