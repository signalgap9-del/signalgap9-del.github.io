import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://signalgap9-del.github.io',
  output: 'static',
  integrations: [sitemap()],
  prerenderConflictBehavior: 'error',
  trailingSlash: 'never',
  build: {
    format: 'file',
  },
});
