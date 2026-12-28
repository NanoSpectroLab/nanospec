// 내용 자동 검사. 어기면 빌드(배포)가 멈춘다.
//  - 논문: 저자 필수(authors_pending 예외), 중복 금지(DOI / 같은 해 같은 제목 / 연도·권·시작 쪽),
//          lab_authors 는 실제 구성원 id
//  - 구성원: 파일 이름 규칙, 동문 기록 일관성(alumni_role), 예시 자리(sample) 경고
//  - 연구: area 값
// 경고(빌드는 계속): 저자 목록이 잘린 논문, 확인 전 구성원, DOI 없는 논문
import fs from 'node:fs';
import path from 'node:path';
import yaml from 'yaml';

const root = process.cwd();
const errors = [];
const warns = [];

const readDir = (d) => fs.readdirSync(path.join(root, d)).filter((f) => f.endsWith('.yaml') || f.endsWith('.md'));
const load = (d, f) => {
  const raw = fs.readFileSync(path.join(root, d, f), 'utf8');
  if (f.endsWith('.md')) return yaml.parse(raw.split('---')[1] ?? '') ?? {};
  return yaml.parse(raw) ?? {};
};
const norm = (s) => String(s).toLowerCase().replace(/[^a-z0-9가-힣]+/g, '');

// ---- 구성원 ----
const people = {};
for (const f of readDir('content/people')) {
  const id = f.replace(/\.yaml$/, '');
  const p = load('content/people', f);
  people[id] = p;
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id)) errors.push(`people/${f}: 파일 이름은 영문 소문자·숫자·하이픈만 쓸 수 있습니다.`);
  if (p.role === 'alumni') {
    if (!p.alumni_role) errors.push(`people/${f}: 동문(role: alumni)은 alumni_role 이 필요합니다.`);
    if (p.outcome === 'graduated' && !(p.education && p.education.length))
      errors.push(`people/${f}: 졸업(graduated)이면 education 에 학위가 있어야 합니다.`);
  }
  if (p.role !== 'alumni' && (p.alumni_role || p.outcome))
    errors.push(`people/${f}: 현재 구성원에 alumni_role/outcome 이 있습니다. (다시 합류한 동문이면 role 만 현재 역할로 두세요.)`);
}
const samples = Object.entries(people).filter(([, p]) => p.sample && p.confirmed).map(([id]) => id);
if (samples.length) warns.push(`구성원 '예시 자리' ${samples.length}개가 공개 상태입니다. 사이트를 열기 전에 실제 사람으로 바꾸거나 confirmed: false 로 하세요: ${samples.join(', ')}`);
const unconfirmed = Object.entries(people).filter(([, p]) => !p.confirmed).map(([id]) => id);
if (unconfirmed.length) warns.push(`확인 전 구성원 ${unconfirmed.length}명은 공개 사이트에 나오지 않습니다: ${unconfirmed.join(', ')}`);

// ---- 논문 ----
const seenDoi = new Map();
const seenTitle = new Map();
const seenCite = new Map();
let truncated = 0;
let noDoi = 0;
for (const f of readDir('content/publications')) {
  const p = load('content/publications', f);
  const tag = `publications/${f}`;
  if (!p.title || !p.year || !p.venue) errors.push(`${tag}: title/year/venue 가 필요합니다.`);
  if ((!p.authors || p.authors.length === 0) && !p.authors_pending)
    errors.push(`${tag}: 저자(authors)가 없습니다. 정말 못 찾을 때만 authors_pending: true 로 두세요.`);
  if (p.doi) {
    const k = p.doi.toLowerCase();
    if (seenDoi.has(k)) errors.push(`${tag}: DOI 중복 (${seenDoi.get(k)})`);
    seenDoi.set(k, f);
  } else if (p.type !== 'chapter') noDoi++;
  const tk = `${p.year}|${norm(p.title)}`;
  if (seenTitle.has(tk)) errors.push(`${tag}: 같은 해 같은 제목 중복 (${seenTitle.get(tk)})`);
  seenTitle.set(tk, f);
  if (p.volume && p.pages) {
    const ck = `${p.year}|${norm(p.venue)}|${p.volume}|${String(p.pages).split(/[-–]/)[0]}`;
    if (seenCite.has(ck)) errors.push(`${tag}: 연도·권·시작 쪽이 같은 논문이 이미 있습니다 (${seenCite.get(ck)})`);
    seenCite.set(ck, f);
  }
  for (const id of p.lab_authors ?? []) {
    if (!people[id]) errors.push(`${tag}: lab_authors 의 '${id}' 가 content/people 에 없습니다.`);
  }
  for (const key of ['corresponding', 'co_first']) {
    for (const n of p[key] ?? []) {
      if (!(p.authors ?? []).includes(n))
        errors.push(`${tag}: ${key} 의 '${n}' 이(가) authors 에 없습니다. 이름이 authors 와 똑같아야 * / † 표시가 붙습니다.`);
    }
  }
  if (p.authors_truncated) truncated++;
}
if (truncated) warns.push(`저자 목록이 잘린 것으로 표시된 논문 ${truncated}편 (authors_truncated). 출판본에서 전체 저자를 확인해 주세요.`);
if (noDoi) warns.push(`DOI 가 없는 논문 ${noDoi}편 (대부분 2018년 이전). Crossref 로 채울 수 있습니다.`);

// ---- 연구 ----
for (const f of readDir('content/research')) {
  const r = load('content/research', f);
  if (!['sers', 'education'].includes(r.area)) errors.push(`research/${f}: area 는 sers 또는 education 이어야 합니다.`);
}

// ---- 교수님 페이지: 콜론(:)이 든 문장은 따옴표로 감싸야 한다 (아니면 목록 항목이 글이 아니라 묶음으로 읽힘) ----
const piData = yaml.parse(fs.readFileSync(path.join(root, 'content/pi.yaml'), 'utf8'));
for (const k of ['positions', 'education', 'service']) {
  (piData[k] ?? []).forEach((x, i) => {
    if (typeof x?.text !== 'string') errors.push(`pi.yaml ${k}[${i}]: text 가 글이 아닙니다. 따옴표를 확인하세요.`);
  });
}

// 관련 링크·사진 띠·사이트 설정
const siteData = yaml.parse(fs.readFileSync(path.join(root, 'content/site.yaml'), 'utf8'));
for (const [i, l] of (yaml.parse(fs.readFileSync(path.join(root, 'content/links.yaml'), 'utf8')) ?? []).entries()) {
  if (!/^https:\/\/\S+$/.test(l?.url ?? '')) errors.push(`links.yaml ${i + 1}번째: url 은 https:// 로 시작해야 합니다.`);
  if (!l?.name_ko && !l?.name_en) errors.push(`links.yaml ${i + 1}번째: 이름이 필요합니다.`);
}
const album = yaml.parse(fs.readFileSync(path.join(root, 'content/album.yaml'), 'utf8')) ?? {};
const albumIds = new Set();
for (const [i, a] of (album.albums ?? []).entries()) {
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(a?.id ?? '')) errors.push(`album.yaml albums ${i + 1}번째: id 는 영문 소문자·숫자·하이픈만 쓸 수 있습니다.`);
  if (albumIds.has(a?.id)) errors.push(`album.yaml albums ${i + 1}번째: id '${a.id}' 중복`);
  albumIds.add(a?.id);
  if (!a?.title_ko && !a?.title_en) errors.push(`album.yaml albums ${i + 1}번째: 이름이 필요합니다.`);
}
const seenPhoto = new Set();
for (const [i, g] of (album.photos ?? []).entries()) {
  if (!g?.photo) { errors.push(`album.yaml photos ${i + 1}번째: photo 가 필요합니다.`); continue; }
  if (seenPhoto.has(g.photo)) errors.push(`album.yaml photos ${i + 1}번째: 같은 사진 '${g.photo}' 이 두 번 있습니다.`);
  seenPhoto.add(g.photo);
  if (!fs.existsSync(path.join(root, 'public/images/album', g.photo))) errors.push(`album.yaml photos ${i + 1}번째: public/images/album/${g.photo} 파일이 없습니다. (파일이 없으면 깨진 그림이 나옵니다)`);
  if (g.album && !albumIds.has(g.album)) errors.push(`album.yaml photos ${i + 1}번째: 앨범 '${g.album}' 이 albums 에 없습니다.`);
}
if (siteData.calendar_embed_url && !String(siteData.calendar_embed_url).startsWith('https://calendar.google.com/')) {
  errors.push('site.yaml: calendar_embed_url 은 https://calendar.google.com/ 로 시작하는 구글 캘린더 퍼가기 주소여야 합니다.');
}

for (const w of warns) console.log(`⚠ ${w}`);
if (errors.length) {
  console.error('\n✖ 내용 검사 실패:');
  for (const e of errors) console.error('  - ' + e);
  process.exit(1);
}
console.log(`✔ 내용 검사 통과 (구성원 ${Object.keys(people).length}, 논문 ${seenTitle.size})`);
