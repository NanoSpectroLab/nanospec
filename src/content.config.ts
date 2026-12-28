import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

// 형식 검사: 필수 항목이 빠지면 빌드가 실패하고, 어느 파일이 문제인지 알려 준다.

const roles = [
  'professor', 'postdoc', 'phd', 'ms', 'visiting', 'teacher',
  'intern', 'staff', 'admin', 'undergrad', 'alumni',
] as const;

const people = defineCollection({
  loader: glob({ pattern: '*.yaml', base: './content/people' }),
  schema: z.object({
    name: z.string().optional(), // 한글 이름 (확인된 것만)
    name_en: z.string(),
    role: z.enum(roles),
    // 책임자가 확인한 사람만 사이트에 공개된다. (확인 전에는 false)
    confirmed: z.boolean().default(false),
    title: z.string().optional(),
    title_en: z.string().optional(),
    alumni_role: z.enum([...roles.filter((r) => r !== 'alumni'), 'other']).optional(),
    outcome: z.enum(['graduated', 'completed', 'left']).optional(),
    current_affiliation: z.string().optional(),    // 동문의 현재 소속 (생략 가능)
    current_affiliation_en: z.string().optional(),
    sample: z.boolean().default(false),            // 화면 구성을 보여 주는 예시 자리. 실제 사람으로 바꾸면 false
    start: z.string().optional(), // "2021-03" 처럼 따옴표로 감쌀 것
    end: z.string().optional(),
    research: z.string().optional(),
    research_en: z.string().optional(),
    email: z.string().optional(),
    photo: z.string().optional(), // public/images/people/ 아래 파일 이름
    github: z.string().optional(),
    aliases: z.array(z.string()).default([]),
    education: z
      .array(z.object({ degree: z.string(), school: z.string(), period: z.string().optional(), note: z.string().optional() }))
      .default([]),
    note: z.string().optional(), // 관리자용 메모 (화면에 안 나옴)
  }),
});

const publications = defineCollection({
  loader: glob({ pattern: '*.yaml', base: './content/publications' }),
  schema: z.object({
    type: z.enum(['journal', 'chapter', 'preprint']),
    year: z.number().int(),
    title: z.string(),
    authors: z.array(z.string()).default([]),
    authors_pending: z.boolean().default(false), // 저자를 정말 못 찾은 경우만
    authors_truncated: z.boolean().default(false), // 저자 목록이 잘린 것으로 의심될 때
    corresponding: z.array(z.string()).default([]), // 교신저자(공동 교신이면 모두). 이름은 authors 와 똑같이
    co_first: z.array(z.string()).default([]), // 공동 1저자(equal contribution)인 사람들. 이름은 authors 와 똑같이
    venue: z.string(),
    volume: z.string().optional(),
    issue: z.string().optional(),
    pages: z.string().optional(),
    publisher: z.string().optional(),
    editors: z.array(z.string()).default([]),
    doi: z.string().optional(),
    lab_authors: z.array(z.string()).default([]), // content/people 의 파일 이름(id)
    sources: z.array(z.string()).default([]),
    notes: z.string().optional(), // 관리자용 메모 (화면에 안 나옴)
  }),
});

const research = defineCollection({
  loader: glob({ pattern: '*.md', base: './content/research' }),
  schema: z.object({
    title: z.string(),
    title_en: z.string(),
    summary: z.string(),
    summary_en: z.string(),
    area: z.enum(['sers', 'education']),
    order: z.number().default(100),
    image: z.string().optional(), // 그래픽 요약 그림 (public/images/research/)
  }),
});

const news = defineCollection({
  loader: glob({ pattern: '*.md', base: './content/news' }),
  schema: z.object({
    date: z.coerce.date(),
    title: z.string(),
    title_en: z.string().optional(),
    pinned: z.boolean().default(false), // true 이면 소식 맨 위에 고정
    detail: z.string().optional(),      // 고정 공지 상자에 보일 안내문 (한국어)
    detail_en: z.string().optional(),   // 같은 안내문 (영어)
  }),
});

export const collections = { people, publications, research, news };
