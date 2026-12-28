import { defineConfig } from 'astro/config';

// 배포 주소는 환경변수로 받는다. (GitHub Actions의 actions/configure-pages 값을 그대로 넘김)
// - github.io 하위 주소, 학교 도메인 모두 같은 코드로 동작한다.
// - 주소를 바꾼 뒤에는 배포를 한 번 다시 돌려야 CSS 경로가 맞는다.
const site = process.env.SITE_URL || 'https://example.github.io';
const base = process.env.BASE_PATH && process.env.BASE_PATH !== '' ? process.env.BASE_PATH : '/';

export default defineConfig({
  site,
  base,
  trailingSlash: 'ignore',
  build: { format: 'directory' },
});
