import fs from 'node:fs';
import path from 'node:path';

const [slug, ...titleParts] = process.argv.slice(2);
if (!slug || titleParts.length === 0) {
  console.error('usage: npm run new:article -- my-slug "Article title"');
  process.exit(2);
}
if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) {
  console.error('slug must be lowercase kebab-case');
  process.exit(2);
}
const file = path.join('src', 'content', 'writing', `${slug}.md`);
if (fs.existsSync(file)) {
  console.error(`${file} already exists`);
  process.exit(1);
}
const title = titleParts.join(' ');
const today = new Date().toISOString().slice(0, 10);
const template = `---
title: ${JSON.stringify(title)}
description: "TODO: one accurate sentence for search and previews."
pubDate: "${today}"
kind: "analysis"
evidence:
  - "TODO: implemented artifact / measured behavior / primary sources / design analysis"
topics:
  - "agent systems"
abstract: "TODO: what the article claims, what evidence it uses, and what it does not claim."
limitations:
  - "TODO: state the main limitation explicitly."
references:
  - title: "TODO: primary source"
    url: "https://example.com"
---

## Problem

TODO.

## Prior art and evidence

TODO.

## Method or system design

TODO.

## Evidence

TODO.

## Implications

TODO.
`;
fs.writeFileSync(file, template);
console.log(`created ${file}`);
