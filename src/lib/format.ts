const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export const PI_NAME = 'H. Chang';

/** 최신 연도 먼저, 같은 해에서는 파일 이름순 */
export const pubSort = (a: { id: string; data: { year: number } }, b: { id: string; data: { year: number } }) =>
  b.data.year - a.data.year || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);

export function fmtDate(d: Date) {
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}.${p(d.getUTCMonth() + 1)}.${p(d.getUTCDate())}`;
}

export const normName = (s: string) => s.replace(/[,.]/g, ' ').toLowerCase().split(/\s+/).filter(Boolean).join(' ');

export interface PubLike {
  authors: string[]; corresponding: string[]; co_first: string[];
  authors_truncated?: boolean; authors_pending?: boolean;
}

/**
 * 저자 목록 HTML.
 *  - 책임교수와 연구실 구성원(content/people 의 aliases)은 굵게
 *  - 교신저자는 이름 뒤에 *, 공동 1저자는 †
 *  - 저자 목록이 잘려 있고 책임교수가 안 보이면, 말줄임 뒤에 책임교수 이름을 따로 붙인다.
 */
export function authorsHtml(p: PubLike, lab: Set<string>, lang: 'ko' | 'en' = 'ko') {
  const { authors, corresponding, co_first } = p;
  if (!authors.length) return p.authors_pending ? '<em>(authors pending)</em>' : '';
  const fmt = (a: string) => {
    const mark = (co_first.includes(a) ? '†' : '') + (corresponding.includes(a) ? '*' : '');
    const text = esc(a).replace(/ /g, '\u00A0') + mark; // 이름 중간에서 줄바꿈되지 않게
    return a === PI_NAME || lab.has(normName(a)) ? `<strong>${text}</strong>` : text;
  };
  let html = authors.map(fmt).join(', ');
  if (p.authors_truncated) {
    html += ', …';
    if (!authors.includes(PI_NAME)) html += lang === 'en' ? ` (incl. <strong>${PI_NAME}</strong>)` : ` (<strong>${PI_NAME}</strong> 포함)`;
  }
  return html;
}

/** 책임교수가 주저자(1저자·공동 1저자·교신저자)이면 그 역할 목록, 아니면 빈 배열 */
export function leadRoles(p: PubLike, lang: 'ko' | 'en' = 'ko') {
  const roles: string[] = [];
  if (p.co_first.includes(PI_NAME)) roles.push(lang === 'en' ? 'Co-first author' : '공동 1저자');
  else if (p.authors[0] === PI_NAME) roles.push(lang === 'en' ? 'First author' : '1저자');
  if (p.corresponding.includes(PI_NAME)) roles.push(lang === 'en' ? 'Corresponding author' : '교신저자');
  return roles;
}

export function citationTail(p: {
  type: string; venue: string; year: number; volume?: string; issue?: string; pages?: string;
  publisher?: string; editors?: string[];
}) {
  const bits: string[] = [];
  if (p.type === 'chapter') {
    const ed = p.editors?.length ? `, ${p.editors.join(', ')} (Ed.)` : '';
    const pg = p.pages ? `, pp. ${p.pages.replace('-', '–')}` : '';
    return `In: <em>${esc(p.venue)}</em>${esc(ed)}, ${esc(p.publisher ?? '')}, ${p.year}${esc(pg)}`;
  }
  let vol = '';
  if (p.volume) vol = p.volume + (p.issue ? `(${p.issue})` : '');
  if (vol) bits.push(vol);
  if (p.pages) bits.push(p.pages.replace('-', '–'));
  return `<em>${esc(p.venue)}</em> <strong>${p.year}</strong>` + (bits.length ? ', ' + esc(bits.join(', ')) : '');
}

/** 소식 정렬: 고정(pinned) 항목이 먼저, 그 안에서는 최신 날짜 순 */
export function newsSort<T extends { data: { pinned?: boolean; date: Date } }>(items: T[]): T[] {
  return [...items].sort((a, b) =>
    Number(!!b.data.pinned) - Number(!!a.data.pinned) || b.data.date.valueOf() - a.data.date.valueOf());
}
