import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const reference = z.object({
  title: z.string().min(1),
  url: z.string().url(),
});

const writing = defineCollection({
  loader: glob({ base: './src/content/writing', pattern: '**/*.{md,mdx}' }),
  schema: z.object({
    title: z.string().min(1),
    description: z.string().min(1),
    pubDate: z.coerce.date(),
    updatedDate: z.coerce.date().optional(),
    kind: z.enum(['analysis', 'synthesis', 'artifact-report', 'field-guide', 'system-report', 'opinion']),
    evidence: z.array(z.string().min(1)).min(1),
    topics: z.array(z.string().min(1)).min(1),
    abstract: z.string().min(1),
    limitations: z.array(z.string().min(1)).min(1),
    references: z.array(reference).min(1),
    draft: z.boolean().default(false),
  }),
});

const writingDe = defineCollection({
  loader: glob({ base: './src/content/writing-de', pattern: '**/*.{md,mdx}' }),
  schema: z.object({
    title: z.string().min(1),
    description: z.string().min(1),
    pubDate: z.coerce.date(),
    updatedDate: z.coerce.date().optional(),
    kind: z.enum(['analysis', 'synthesis', 'artifact-report', 'field-guide', 'system-report', 'opinion']),
    evidence: z.array(z.string().min(1)).min(1),
    topics: z.array(z.string().min(1)).min(1),
    abstract: z.string().min(1),
    limitations: z.array(z.string().min(1)).min(1),
    references: z.array(reference).min(1),
    draft: z.boolean().default(false),
  }),
});

export const collections = { writing, writingDe };
