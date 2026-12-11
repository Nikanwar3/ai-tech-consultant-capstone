import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import {
  getAcceptedExamples,
  getEdits,
  getFewShotExamples,
  getRewrites,
  recordApproved,
  recordEdited,
  recordRewritten,
} from '../src/learning';

describe('learning storage (JSONL files under a data dir)', () => {
  let tmpDir: string;

  beforeEach(() => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'learning-test-'));
  });

  afterEach(() => {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('records an approved draft as a few-shot example', () => {
    recordApproved({ emailId: 'e1', kind: 'how_to', draftText: 'Here is how...', timestamp: '2026-01-01T00:00:00Z' }, tmpDir);

    const examples = getAcceptedExamples(tmpDir);
    expect(examples).toHaveLength(1);
    expect(examples[0]).toEqual({
      emailId: 'e1',
      kind: 'how_to',
      draftText: 'Here is how...',
      timestamp: '2026-01-01T00:00:00Z',
    });
    expect(fs.existsSync(path.join(tmpDir, 'accepted_examples.jsonl'))).toBe(true);
  });

  it('records an edit as an (original, edited) pair', () => {
    recordEdited(
      { emailId: 'e2', kind: 'refund_request', originalDraft: 'original text', editedText: 'edited text', timestamp: '2026-01-02T00:00:00Z' },
      tmpDir,
    );

    const edits = getEdits(tmpDir);
    expect(edits).toHaveLength(1);
    expect(edits[0]?.originalDraft).toBe('original text');
    expect(edits[0]?.editedText).toBe('edited text');
  });

  it('records a from-scratch rewrite', () => {
    recordRewritten(
      { emailId: 'e3', kind: 'complaint', originalDraft: 'bad draft', humanReply: 'what the human actually sent', timestamp: '2026-01-03T00:00:00Z' },
      tmpDir,
    );

    const rewrites = getRewrites(tmpDir);
    expect(rewrites).toHaveLength(1);
    expect(rewrites[0]?.humanReply).toBe('what the human actually sent');
  });

  it('appends multiple records to the same file across calls', () => {
    recordApproved({ emailId: 'e1', kind: 'how_to', draftText: 'first', timestamp: '2026-01-01T00:00:00Z' }, tmpDir);
    recordApproved({ emailId: 'e2', kind: 'how_to', draftText: 'second', timestamp: '2026-01-02T00:00:00Z' }, tmpDir);
    recordApproved({ emailId: 'e3', kind: 'refund_request', draftText: 'third', timestamp: '2026-01-03T00:00:00Z' }, tmpDir);

    expect(getAcceptedExamples(tmpDir)).toHaveLength(3);
  });

  it('getFewShotExamples filters by kind and returns most-recent-first, capped at the limit', () => {
    recordApproved({ emailId: 'e1', kind: 'how_to', draftText: 'how-to #1', timestamp: '2026-01-01T00:00:00Z' }, tmpDir);
    recordApproved({ emailId: 'e2', kind: 'refund_request', draftText: 'refund #1', timestamp: '2026-01-02T00:00:00Z' }, tmpDir);
    recordApproved({ emailId: 'e3', kind: 'how_to', draftText: 'how-to #2', timestamp: '2026-01-03T00:00:00Z' }, tmpDir);
    recordApproved({ emailId: 'e4', kind: 'how_to', draftText: 'how-to #3', timestamp: '2026-01-04T00:00:00Z' }, tmpDir);

    const examples = getFewShotExamples('how_to', 2, tmpDir);
    expect(examples).toHaveLength(2);
    // Most recent first.
    expect(examples[0]?.draftText).toBe('how-to #3');
    expect(examples[1]?.draftText).toBe('how-to #2');
    // Wrong kind excluded.
    expect(examples.some((e) => e.kind === 'refund_request')).toBe(false);
  });

  it('returns an empty array when nothing has been recorded yet', () => {
    expect(getAcceptedExamples(tmpDir)).toEqual([]);
    expect(getEdits(tmpDir)).toEqual([]);
    expect(getRewrites(tmpDir)).toEqual([]);
    expect(getFewShotExamples('how_to', 3, tmpDir)).toEqual([]);
  });

  it('skips a malformed trailing line instead of throwing', () => {
    const filePath = path.join(tmpDir, 'accepted_examples.jsonl');
    fs.mkdirSync(tmpDir, { recursive: true });
    fs.writeFileSync(
      filePath,
      `${JSON.stringify({ emailId: 'e1', kind: 'how_to', draftText: 'ok', timestamp: '2026-01-01T00:00:00Z' })}\n{not valid json\n`,
    );
    expect(getAcceptedExamples(tmpDir)).toHaveLength(1);
  });
});
