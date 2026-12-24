import fs from 'node:fs';
import path from 'node:path';

const distWriting = path.join('dist', 'writing');
const targetWriting = path.join('writing');
if (!fs.existsSync(distWriting)) {
  console.error('dist/writing does not exist; run npm run build first');
  process.exit(2);
}
let copied = 0;
for (const file of fs.readdirSync(distWriting)) {
  if (!file.endsWith('.html')) continue;
  fs.copyFileSync(path.join(distWriting, file), path.join(targetWriting, file));
  copied += 1;
}
if (fs.existsSync(path.join('dist', '_astro'))) {
  fs.cpSync(path.join('dist', '_astro'), '_astro', { recursive: true });
}
const distDe = path.join('dist', 'de');
if (fs.existsSync(distDe)) {
  fs.cpSync(distDe, 'de', { recursive: true });
  console.log('synced de/ tree');
}
console.log(`copied ${copied} generated writing pages into writing/ and synced _astro assets`);
