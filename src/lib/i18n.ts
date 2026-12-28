export type Lang = 'ko' | 'en';

export const tr = (lang: Lang, ko?: string | null, en?: string | null) =>
  lang === 'en' ? en || ko || '' : ko || en || '';

const base = import.meta.env.BASE_URL.replace(/\/$/, '');

/** public/ 안의 파일 주소 */
export const asset = (p: string) => `${base}/${p.replace(/^\//, '')}`;

/** 페이지 주소. lang 에 맞는 접두어(/en)를 붙인다. */
export function href(lang: Lang, p = '') {
  const clean = p.replace(/^\/+|\/+$/g, '');
  const parts = [lang === 'en' ? 'en' : '', clean].filter(Boolean).join('/');
  return parts ? `${base}/${parts}/` : `${base}/`;
}

export const ui = {
  nav: {
    research: { ko: '연구', en: 'Research' },
    members: { ko: '구성원', en: 'Members' },
    publications: { ko: '논문', en: 'Publications' },
    news: { ko: '소식', en: 'News' },
    facilities: { ko: '연구 장비', en: 'Facilities' },
    album: { ko: '앨범', en: 'Album' },
    'science-education': { ko: '과학교육', en: 'Science Education' },
    contact: { ko: '연락처', en: 'Contact' },
  },
  home: {
    research: { ko: '연구 주제', en: 'Research Topics' },
    news: { ko: '최근 소식', en: 'Latest News' },
    pubs: { ko: '최근 논문', en: 'Recent Publications' },
    more: { ko: '더 보기', en: 'View all' },
    papers: { ko: '발표 논문', en: 'Publications' },
    sinceYear: { ko: '최근 논문', en: 'Latest' },
    flow: { ko: '우리가 하는 일', en: 'What we do' },
    flow1: { ko: '나노물질', en: 'Nanomaterials' },
    flow1d: { ko: '금속 나노구조와 그래핀 양자점의 광학 특성', en: 'Optical properties of metal nanostructures and graphene quantum dots' },
    flow2: { ko: '라만 분광', en: 'Raman spectroscopy' },
    flow2d: { ko: '분자의 진동 신호를 증폭해 읽어냄', en: 'Amplifying and reading molecular vibrational signals' },
    flow3: { ko: '진단 · 센서', en: 'Diagnosis & sensors' },
    flow3d: { ko: '조기 질병 진단과 환경 안전을 위한 센서', en: 'Sensors for early disease detection and environmental safety' },
    gallery: { ko: '연구실 모습', en: 'Lab life' },
    allPhotos: { ko: '사진 더 보기', en: 'More photos' },
    calendar: { ko: '연구실 일정', en: 'Lab calendar' },
    pinned: { ko: '공지', en: 'Notice' },
  },
  roles: {
    professor: { ko: '책임연구자', en: 'Principal Investigator' },
    postdoc: { ko: '박사후연구원', en: 'Postdoctoral Researchers' },
    phd: { ko: '박사과정', en: 'Ph.D. Students' },
    ms: { ko: '석사과정', en: 'M.S. Students' },
    visiting: { ko: '방문연구원', en: 'Visiting Researchers' },
    teacher: { ko: '파견교사', en: 'Teacher Fellows' },
    intern: { ko: '인턴', en: 'Interns' },
    staff: { ko: '연구원', en: 'Staff' },
    admin: { ko: '행정', en: 'Administration' },
    undergrad: { ko: '학부연구생', en: 'Undergraduate Researchers' },
    alumni: { ko: '동문', en: 'Alumni' },
    other: { ko: '기타', en: 'Other' },
  },
  position: {
    professor: { ko: '책임연구자', en: 'Principal Investigator' },
    postdoc: { ko: '박사후연구원', en: 'Postdoctoral Researcher' },
    phd: { ko: '박사과정', en: 'Ph.D. Student' },
    ms: { ko: '석사과정', en: 'M.S. Student' },
    visiting: { ko: '방문연구원', en: 'Visiting Researcher' },
    teacher: { ko: '파견교사', en: 'Teacher Fellow' },
    intern: { ko: '인턴', en: 'Intern' },
    staff: { ko: '연구원', en: 'Research Staff' },
    admin: { ko: '행정', en: 'Administrator' },
    undergrad: { ko: '학부연구생', en: 'Undergraduate Researcher' },
    other: { ko: '기타', en: 'Other' },
  },
  members: {
    current: { ko: '현재 구성원', en: 'Current Members' },
    alumni: { ko: '동문 (Alumni)', en: 'Alumni' },
    positionThen: { ko: '당시 직위', en: 'Position (then)' },
    now: { ko: '현재 소속', en: 'Current affiliation' },
    sample: { ko: '예시', en: 'Sample' },
  },
  common: {
    email: { ko: '이메일', en: 'Email' },
    na: { ko: 'N.A.', en: 'N.A.' },
    period: { ko: '기간', en: 'Period' },
    research: { ko: '연구', en: 'Research' },
    name: { ko: '이름', en: 'Name' },
    status: { ko: '상태', en: 'Status' },
    draftNote: { ko: '검토 중인 초안입니다.', en: 'Draft under review.' },
  },
} as const;

export const t = (lang: Lang, entry: { ko: string; en: string }) => entry[lang];
