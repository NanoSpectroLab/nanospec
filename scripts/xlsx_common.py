"""엑셀 입력표 가져오기/내보내기에서 같이 쓰는 도구.

- export-xlsx.py : 현재 content/ 내용을 엑셀 입력표로 내보낸다.
- import-xlsx.py : 채운 엑셀을 content/ 파일로 바꾼다.
필요한 것: python3, openpyxl, pyyaml
"""
import datetime
import os
import re
import unicodedata

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def C(*parts):
    return os.path.join(ROOT, "content", *parts)


# ---------- 값 이름 (엑셀에는 한국어, 파일에는 코드) ----------
ROLE_KO = {
    "professor": "책임연구자", "postdoc": "박사후연구원", "phd": "박사과정", "ms": "석사과정",
    "visiting": "방문연구원", "teacher": "파견교사", "intern": "인턴", "staff": "연구원",
    "admin": "행정", "undergrad": "학부연구생", "alumni": "동문",
}
ROLE_FROM_KO = {v: k for k, v in ROLE_KO.items()}
ALUMNI_ROLE_KO = {k: v for k, v in ROLE_KO.items() if k != "alumni"}
ALUMNI_ROLE_KO["other"] = "기타"
ALUMNI_ROLE_FROM_KO = {v: k for k, v in ALUMNI_ROLE_KO.items()}
OUTCOME_KO = {"graduated": "학위 취득", "completed": "수료", "left": "학위 없이 떠남"}
OUTCOME_FROM_KO = {v: k for k, v in OUTCOME_KO.items()}
AREA_KO = {"sers": "나노분광·SERS", "education": "과학교육"}
AREA_FROM_KO = {v: k for k, v in AREA_KO.items()}
TYPE_KO = {"journal": "학술지", "chapter": "단행본 챕터", "preprint": "프리프린트"}
TYPE_FROM_KO = {v: k for k, v in TYPE_KO.items()}

# ---------- 시트 이름 ----------
S_GUIDE = "안내"
S_PEOPLE = "구성원"
S_PUBFIX = "논문 확인"
S_PUBADD = "논문 추가"
S_EQUIP = "장비"
S_NEWS = "소식"
S_RESEARCH = "연구 주제"
S_TODO = "수집 체크리스트"
S_SETTINGS = "사이트 설정"
S_LINKS = "관련 링크"
S_ALBUMS = "앨범 목록"
S_PHOTOS = "앨범 사진"

# (키, 엑셀 머리글, 열 너비)
PEOPLE_COLS = [
    ("id", "파일 id", 16),
    ("confirmed", "공개 확인 (Y/N)", 11),
    ("name", "한글 이름", 11),
    ("name_en", "영문 이름 *필수", 18),
    ("title", "직위 (한국어)", 11),
    ("title_en", "직위 (영어)", 18),
    ("role", "현재 역할", 13),
    ("start", "시작 (YYYY-MM)", 12),
    ("end", "종료 (YYYY-MM)", 12),
    ("research", "연구 주제 (한국어)", 36),
    ("research_en", "연구 주제 (영어)", 36),
    ("email", "이메일", 24),
    ("photo", "사진 파일명", 20),
    ("consent", "사진 공개 동의", 11),
    ("aliases", "논문 저자 표기 (; 로 구분)", 30),
    ("alumni_role", "동문: 당시 직위", 13),
    ("outcome", "동문: 결과 (사이트에 안 나옴)", 13),
    ("affil", "동문: 현재 소속 (한국어, 생략 가능)", 26),
    ("affil_en", "동문: 현재 소속 (영어)", 26),
    ("degree", "학위 (예: M.S.)", 10),
    ("school", "학위 학교", 24),
    ("period", "학위 기간", 18),
    ("thesis", "학위논문 제목", 30),
    ("sample", "예시 자리 (Y/N)", 10),
    ("note", "메모 (사이트에 안 나옴)", 32),
]
PUBFIX_COLS = [
    ("id", "파일 id", 26),
    ("year", "연도", 7),
    ("title", "제목", 44),
    ("issues", "확인할 것", 34),
    ("current_authors", "현재 등록된 저자 (참고, * 교신 † 공동1저자)", 48),
    ("authors", "전체 저자 입력 (; 로 구분, 논문 순서, * 교신저자, † 공동 1저자)", 52),
    ("corresponding", "교신저자 (; 로 구분)", 18),
    ("doi", "DOI", 28),
    ("new_title", "제목 수정 (필요할 때만)", 30),
    ("done", "완료 (Y)", 8),
    ("note", "메모", 24),
]
PUBADD_COLS = [
    ("year", "연도", 8),
    ("type", "유형", 12),
    ("title", "제목", 44),
    ("authors", "저자 (; 로 구분, 'F. Surname', * 교신저자, † 공동 1저자)", 52),
    ("venue", "학술지 / 책 이름", 30),
    ("volume", "권", 7),
    ("issue", "호", 7),
    ("pages", "쪽 / 논문번호", 12),
    ("doi", "DOI", 28),
    ("lab_authors", "연구실 구성원 id (; 로 구분)", 24),
    ("note", "메모", 28),
]
EQUIP_COLS = [
    ("name_ko", "한글 이름", 30),
    ("name_en", "영문 이름", 40),
    ("spec", "사양 / 모델", 24),
    ("photo", "사진 파일명", 22),
    ("note", "메모 (사이트에 안 나옴)", 30),
]
NEWS_COLS = [
    ("id", "파일 id", 30),
    ("date", "날짜 (YYYY-MM-DD)", 15),
    ("title", "제목 (한국어)", 48),
    ("title_en", "제목 (영어)", 48),
    ("body", "본문 (선택, 사이트에 안 나옴)", 30),
    ("pinned", "상단 고정 (Y/N)", 12),
    ("detail", "고정 안내문 (한국어)", 44),
    ("detail_en", "고정 안내문 (영어)", 44),
]
RESEARCH_COLS = [
    ("id", "파일 id", 26),
    ("area", "분야", 14),
    ("order", "순서", 7),
    ("title", "제목 (한국어)", 30),
    ("title_en", "제목 (영어)", 36),
    ("summary", "요약 (한국어)", 52),
    ("summary_en", "요약 (영어)", 52),
    ("image", "그림 파일명", 20),
]
TODO_COLS = [
    ("no", "번호", 6),
    ("kind", "구분", 11),
    ("item", "항목", 34),
    ("why", "내용 · 이유", 62),
    ("where", "입력할 곳", 18),
    ("status", "진행", 11),
    ("who", "담당", 10),
    ("note", "메모", 28),
]


# ---------- 값 다루기 ----------
def s(v):
    """엑셀 셀 값을 문자열로. 비어 있으면 ''."""
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def month(v):
    """2021-03 / 2021.3 / 2021/03 / 날짜 셀 → '2021-03'. 해석 못 하면 그대로."""
    if isinstance(v, (datetime.datetime, datetime.date)):
        return f"{v.year:04d}-{v.month:02d}"
    t = s(v)
    m = re.match(r"^(\d{4})[.\-/\s]+(\d{1,2})(?:[.\-/]\d{1,2})?$", t)
    return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}" if m else t


def day(v):
    if isinstance(v, (datetime.datetime, datetime.date)):
        return (v.date() if isinstance(v, datetime.datetime) else v).isoformat()
    t = s(v)
    m = re.match(r"^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})$", t)
    return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else t


def slug(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def split_list(text, seps=";\n"):
    parts = re.split("[" + re.escape(seps) + "]", text)
    return [p.strip() for p in parts if p.strip()]


def prune(x):
    """비교용: 빈 값(None, '', [], {})을 없앤다. False 는 남긴다."""
    if isinstance(x, dict):
        out = {k: prune(v) for k, v in x.items()}
        return {k: v for k, v in out.items() if v not in (None, "", [], {})}
    if isinstance(x, list):
        return [prune(v) for v in x]
    return x


# ---------- 파일 읽기·쓰기 ----------
def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def dump_yaml_text(data):
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=1000, default_flow_style=False)


def load_md(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    parts = raw.split("---\n", 2)
    if len(parts) < 3:
        return {}, raw
    return (yaml.safe_load(parts[1]) or {}), parts[2].lstrip("\n").rstrip("\n")


def md_text(fm, body=""):
    return "---\n" + dump_yaml_text(fm) + "---\n" + (f"\n{body}\n" if body else "")


STOP = {"a", "an", "the", "of", "for", "and", "in", "on", "by", "with", "to", "using", "from"}


def make_pub_id(year, authors, title):
    sur = authors[0].replace("*", "").split()[-1] if authors else "anon"
    words = [w for w in slug(title).split("-") if w and w not in STOP][:3]
    return "-".join([str(year), slug(sur)] + words)


# ---- 사이트 설정 (content/site.yaml 의 한 줄짜리 값) ----
# (키, 설명, 종류)  종류: text | bool
SETTINGS = [
    ("name", "연구실 이름", "text"),
    ("institution_ko", "대학 이름 (한국어)", "text"),
    ("institution_en", "대학 이름 (영어)", "text"),
    ("department_ko", "소속 (한국어) — 학부/학과 표기 확인 필요", "text"),
    ("department_en", "소속 (영어)", "text"),
    ("address_ko", "주소 (한국어)", "text"),
    ("address_en", "주소 (영어)", "text"),
    ("phone", "전화번호", "text"),
    ("email", "대표 이메일", "text"),
    ("scholar_url", "구글 스칼라 주소", "text"),
    ("map_query", "지도 검색어 (비우면 지도 없이 링크만)", "text"),
    ("calendar_embed_url", "구글 캘린더 퍼가기 주소 (비우면 달력 없음)", "text"),
]
SETTINGS_COLS = [("key", "설정 키", 22), ("desc", "설명", 46), ("value", "값", 70)]
LINKS_COLS = [
    ("name_ko", "이름 (한국어)", 30),
    ("name_en", "이름 (영어)", 44),
    ("url", "주소 (https://로 시작)", 60),
]
ALBUMS_COLS = [
    ("id", "앨범 id (영문 소문자·숫자·하이픈, 비우면 자동)", 26),
    ("title_ko", "앨범 이름 (한국어)", 30),
    ("title_en", "앨범 이름 (영어)", 34),
]
PHOTOS_COLS = [
    ("photo", "사진 파일명 (public/images/album/)", 30),
    ("album", "앨범 (앨범 목록의 한국어 이름)", 22),
    ("date", "날짜 (YYYY-MM-DD)", 14),
    ("caption_ko", "설명 (한국어)", 34),
    ("caption_en", "설명 (영어)", 34),
    ("home", "첫 페이지에 표시 (Y/N)", 14),
    ("consent", "얼굴이 나오면 공개 동의 (Y/N/해당없음)", 18),
]
