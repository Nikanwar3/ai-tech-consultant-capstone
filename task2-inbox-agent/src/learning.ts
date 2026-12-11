import fs from 'node:fs';
import path from 'node:path';
import { DATA_DIR } from './config';
import type { AcceptedExample, EditRecord, EmailKind, RewriteRecord } from './types';

// HUMAN-IN-THE-LOOP LEARNING, persisted as append-only JSONL files under data/:
//
//   - Human sends draft as-is (approved)  -> accepted_examples.jsonl
//       Stored verbatim as a few-shot example of "good tone" for that kind; draft.ts
//       feeds the most recent examples for a kind back into the system prompt so future
//       drafts imitate what was already judged good.
//
//   - Human edits before sending (edited) -> edits.jsonl
//       Stored as an (originalDraft, editedText) pair — a record of exactly what the
//       agent needs to fix. Not currently auto-applied to prompts (kept simple per the
//       capstone scope), but it's the inspectable raw material a future iteration would
//       mine for correction patterns.
//
//   - Human writes their own reply from scratch (rewritten) -> rewrites.jsonl
//       The heaviest signal available: the draft was unusable, meaning classification or
//       the whole approach was likely wrong for this email. Kept separate from edits so
//       it's trivial to audit "how often are we completely missing the mark" per kind.
//
// Each function takes an optional `dataDir` so tests can point at a throwaway temp
// directory instead of touching the real data/ folder.

function appendJsonl(filePath: string, entry: unknown): void {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.appendFileSync(filePath, `${JSON.stringify(entry)}\n`);
}

function readJsonl<T>(filePath: string): T[] {
  if (!fs.existsSync(filePath)) return [];
  const lines = fs.readFileSync(filePath, 'utf-8').split('\n');
  const records: T[] = [];
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    try {
      records.push(JSON.parse(trimmed) as T);
    } catch {
      // Skip a malformed/partial last line rather than failing the whole read.
    }
  }
  return records;
}

export function recordApproved(entry: AcceptedExample, dataDir: string = DATA_DIR): void {
  appendJsonl(path.join(dataDir, 'accepted_examples.jsonl'), entry);
}

export function recordEdited(entry: EditRecord, dataDir: string = DATA_DIR): void {
  appendJsonl(path.join(dataDir, 'edits.jsonl'), entry);
}

export function recordRewritten(entry: RewriteRecord, dataDir: string = DATA_DIR): void {
  appendJsonl(path.join(dataDir, 'rewrites.jsonl'), entry);
}

export function getAcceptedExamples(dataDir: string = DATA_DIR): AcceptedExample[] {
  return readJsonl<AcceptedExample>(path.join(dataDir, 'accepted_examples.jsonl'));
}

export function getEdits(dataDir: string = DATA_DIR): EditRecord[] {
  return readJsonl<EditRecord>(path.join(dataDir, 'edits.jsonl'));
}

export function getRewrites(dataDir: string = DATA_DIR): RewriteRecord[] {
  return readJsonl<RewriteRecord>(path.join(dataDir, 'rewrites.jsonl'));
}

// Most-recent-first few-shot examples for a given kind, for draft.ts to inject into the
// system prompt. Capped at `limit` so the prompt doesn't grow unbounded over time.
export function getFewShotExamples(kind: EmailKind, limit = 3, dataDir: string = DATA_DIR): AcceptedExample[] {
  return getAcceptedExamples(dataDir)
    .filter((ex) => ex.kind === kind)
    .slice(-limit)
    .reverse();
}
