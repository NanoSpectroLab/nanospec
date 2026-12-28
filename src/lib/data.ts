import fs from 'node:fs';
import path from 'node:path';
import yaml from 'yaml';

const root = process.cwd();

export function readYaml<T = any>(file: string): T {
  return yaml.parse(fs.readFileSync(path.join(root, file), 'utf8')) as T;
}

// 개발·검토용: PUBLIC_SHOW_DRAFT=1 이면 '확인 전' 항목도 보여 준다. 공개 배포에서는 항상 꺼져 있다.
export const SHOW_DRAFT = import.meta.env.PUBLIC_SHOW_DRAFT === '1';

export const site = readYaml<any>('content/site.yaml');
export const pi = readYaml<any>('content/pi.yaml');

/** content/pi.yaml 같은 목록 항목: draft: true 이면 확인 전까지 숨김 */
export const shown = (item: { draft?: boolean }) => SHOW_DRAFT || !item.draft;

/** 관련 링크 (content/links.yaml) */
export const links: { name_ko: string; name_en?: string; url: string }[] = readYaml('content/links.yaml') ?? [];
/** 사진 앨범 (content/album.yaml). 사진이 없으면 앨범 메뉴·홈 사진 띠는 나오지 않는다. */
export type AlbumPhoto = { photo: string; album?: string; date?: string | Date; caption_ko?: string; caption_en?: string; home?: boolean };
const albumRaw = readYaml<any>('content/album.yaml') ?? {};
export const albums: { id: string; title_ko: string; title_en?: string }[] = albumRaw.albums ?? [];
export const photos: AlbumPhoto[] = ((albumRaw.photos ?? []) as AlbumPhoto[])
  .map((p) => ({ ...p, date: p.date ? new Date(p.date as any).toISOString().slice(0, 10) : '' }))
  .sort((a, b) => String(b.date).localeCompare(String(a.date)));
export const homePhotos = photos.filter((p) => p.home).slice(0, 6);

/** 연구실 구성원의 논문 저자 표기 모음(content/people/*.yaml 의 name_en, aliases). 논문 목록에서 굵게 표시한다. */
const normName = (s: string) => s.replace(/[,.]/g, ' ').toLowerCase().split(/\s+/).filter(Boolean).join(' ');
export const labNames: Set<string> = new Set(
  fs.readdirSync(path.join(root, 'content/people'))
    .filter((f) => f.endsWith('.yaml'))
    .flatMap((f) => {
      const d = readYaml<any>(`content/people/${f}`) ?? {};
      if (d.sample) return [];
      return [d.name_en, ...(d.aliases ?? [])].filter(Boolean).map(normName);
    }),
);
