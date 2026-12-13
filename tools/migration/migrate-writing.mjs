import fs from 'node:fs';
import path from 'node:path';
import * as cheerio from 'cheerio';
import TurndownService from 'turndown';
import { gfm } from 'turndown-plugin-gfm';

const root = process.cwd();
const sourceDir = path.join(root, 'writing');
const outDir = path.join(root, 'src', 'content', 'writing');
fs.mkdirSync(outDir, { recursive: true });

const turndown = new TurndownService({
  headingStyle: 'atx',
  codeBlockStyle: 'fenced',
  bulletListMarker: '-',
  emDelimiter: '*',
});
turndown.use(gfm);

const kindByFile = new Map(Object.entries({
  'agent-architecture-evals.html': 'analysis',
  'agent-harnesses-rlvr-engineering.html': 'synthesis',
  'agent-operations-production.html': 'synthesis',
  'agents.html': 'artifact-report',
  'bounded-deterministic-simulation-patent.html': 'system-report',
  'cad-agents-rust-benchmarks.html': 'analysis',
  'freightscaler.html': 'system-report',
  'graphrag-ecommerce.html': 'artifact-report',
  'manufacturing-ai-agents-verification.html': 'analysis',
  'multimodal-agent-architecture.html': 'system-report',
  'onprem-ai-services.html': 'opinion',
  'onprem-llm.html': 'field-guide',
  'oss-stack.html': 'field-guide',
  'postgres-internals.html': 'field-guide',
  'rl-environments-data-engines.html': 'analysis',
  'tenant-rag.html': 'field-guide',
  'vericad-oracle-design.html': 'artifact-report',
}));

function yamlString(value) {
  return JSON.stringify(String(value).replace(/\s+/g, ' ').trim());
}
function yamlArray(values, indent = '') {
  return values.map((value) => `${indent}- ${yamlString(value)}`).join('\n');
}
function findHeading($, words) {
  return $('h2').filter((_, el) => {
    const text = $(el).text().toLowerCase();
    return words.some((word) => text.includes(word));
  }).first();
}
function textList($, heading) {
  const words = heading === 'limitations' ? ['limitation', 'limits', 'trade-off', 'caveat'] : [heading];
  const h = findHeading($, words);
  if (!h.length) return [];
  const items = [];
  let node = h.next();
  while (node.length && !/^h[23]$/i.test(node[0].tagName || '')) {
    if (node.is('ul,ol')) node.find('li').each((_, li) => items.push($(li).text().trim()));
    node = node.next();
  }
  return items.filter(Boolean);
}
function referenceList($) {
  const h = findHeading($, ['references', 'sources', 'evidence map']);
  if (!h.length) return [];
  const refs = [];
  let node = h.next();
  while (node.length && !/^h[23]$/i.test(node[0].tagName || '')) {
    if (node.is('ul,ol')) {
      node.find('li').each((_, li) => {
        const a = $(li).find('a').first();
        const url = a.attr('href');
        const title = a.text().trim() || $(li).text().trim();
        if (url && url.startsWith('http')) refs.push({ title, url });
      });
    }
    if (node.is('table')) {
      node.find('tr').each((_, tr) => {
        const a = $(tr).find('a[href^="http"]').first();
        const url = a.attr('href');
        const title = a.text().trim();
        if (url && title) refs.push({ title, url });
      });
    }
    node = node.next();
  }
  return refs;
}
function removeSection($, heading) {
  const words = heading === 'limitations' ? ['limitation', 'limits', 'trade-off', 'caveat'] : [heading];
  const h = findHeading($, words);
  if (!h.length) return;
  const nodes = [h[0]];
  let node = h.next();
  while (node.length && !/^h2$/i.test(node[0].tagName || '')) {
    nodes.push(node[0]);
    node = node.next();
  }
  $(nodes).remove();
}
function jsonLdAbout($) {
  let about = [];
  $('script[type="application/ld+json"]').each((_, el) => {
    try {
      const data = JSON.parse($(el).text());
      if (Array.isArray(data.about)) about = data.about.filter((x) => typeof x === 'string');
    } catch {}
  });
  return about.slice(0, 6);
}

const files = fs.readdirSync(sourceDir)
  .filter((file) => file.endsWith('.html') && !['index.html', 'roadmap.html'].includes(file))
  .sort();
const skipped = [];

for (const file of files) {
  const slug = file.replace(/\.html$/, '');
  const html = fs.readFileSync(path.join(sourceDir, file), 'utf8');
  const $ = cheerio.load(html);
  const title = $('h1').first().text().trim() || $('title').text().split('|')[0].trim();
  const description = $('meta[name="description"]').attr('content') || $('.abstract p').first().text().trim();
  const abstract = $('.abstract p').first().text().trim();
  const pubDate = $('meta[property="article:published_time"]').attr('content') || '2026-12-04';
  const limitations = textList($, 'limitations');
  const references = referenceList($);
  if (!abstract || limitations.length === 0 || references.length === 0) {
    skipped.push({ file, abstract: Boolean(abstract), limitations: limitations.length, references: references.length });
    continue;
  }

  const body = $('body').clone();
  body.find('script,style,.backnav,a.back,.abstract,.cta,.sources').remove();
  body.find('h1').first().remove();
  body.find('p.meta').first().remove();
  const fragment = cheerio.load(`<div id="article-root">${body.html() || ''}</div>`);
  removeSection(fragment, 'limitations');
  removeSection(fragment, 'references');
  const markdown = turndown.turndown(fragment('#article-root').html() || '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
  const topics = jsonLdAbout($).length ? jsonLdAbout($) : ['agent systems'];
  const refsYaml = references.map((ref) => `  - title: ${yamlString(ref.title)}\n    url: ${yamlString(ref.url)}`).join('\n');
  const output = `---\ntitle: ${yamlString(title)}\ndescription: ${yamlString(description)}\npubDate: ${yamlString(pubDate)}\nkind: ${yamlString(kindByFile.get(file) || 'analysis')}\nevidence:\n${yamlArray(['migrated legacy article; evidence status remains as stated in the text'], '  ')}\ntopics:\n${yamlArray(topics, '  ')}\nabstract: ${yamlString(abstract)}\nlimitations:\n${yamlArray(limitations, '  ')}\nreferences:\n${refsYaml}\n---\n\n${markdown}\n`;
  fs.writeFileSync(path.join(outDir, `${slug}.md`), output);
}

console.log(`migrated ${files.length - skipped.length} writing articles`);
if (skipped.length) {
  console.log('skipped:');
  for (const item of skipped) console.log(JSON.stringify(item));
}
