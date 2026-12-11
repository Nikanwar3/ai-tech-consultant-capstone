import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import {
  AUTO_SEND_STREAK_THRESHOLD,
  emptyAutonomyState,
  emptyKindState,
  loadAutonomyState,
  recordOutcome,
  saveAutonomyState,
} from '../src/autonomy';
import { ALL_KINDS } from '../src/types';

describe('autonomy — pure streak/promotion/demotion logic', () => {
  it('starts every kind at streak 0 with auto-send disabled', () => {
    const state = emptyAutonomyState();
    for (const kind of ALL_KINDS) {
      expect(state[kind]).toEqual(emptyKindState());
    }
  });

  it('does not mutate the input state (pure function)', () => {
    const state = emptyAutonomyState();
    const snapshotBefore = JSON.parse(JSON.stringify(state));
    recordOutcome(state, 'how_to', 'approved');
    expect(state).toEqual(snapshotBefore);
  });

  it('increments the streak on each approval but stays below the threshold short of 20', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD - 1; i += 1) {
      state = recordOutcome(state, 'how_to', 'approved');
    }
    expect(state.how_to.streak).toBe(AUTO_SEND_STREAK_THRESHOLD - 1);
    expect(state.how_to.autoSendEnabled).toBe(false);
    expect(state.how_to.totalApproved).toBe(AUTO_SEND_STREAK_THRESHOLD - 1);
  });

  it('promotes a kind to auto-send exactly at the 20th consecutive approval', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'how_to', 'approved');
    }
    expect(state.how_to.streak).toBe(AUTO_SEND_STREAK_THRESHOLD);
    expect(state.how_to.autoSendEnabled).toBe(true);
  });

  it('only promotes the kind that earned the streak, leaving other kinds untouched', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'how_to', 'approved');
    }
    expect(state.refund_request).toEqual(emptyKindState());
  });

  it('demotes immediately on an edit, even from a long streak', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'how_to', 'approved');
    }
    expect(state.how_to.autoSendEnabled).toBe(true);

    state = recordOutcome(state, 'how_to', 'edited');
    expect(state.how_to.streak).toBe(0);
    expect(state.how_to.autoSendEnabled).toBe(false);
    expect(state.how_to.totalEdited).toBe(1);
  });

  it('demotes immediately on a from-scratch rewrite', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'refund_request', 'approved');
    }
    state = recordOutcome(state, 'refund_request', 'rewritten');
    expect(state.refund_request.streak).toBe(0);
    expect(state.refund_request.autoSendEnabled).toBe(false);
    expect(state.refund_request.totalRewritten).toBe(1);
  });

  it('demotes an auto-sent kind when a human later flags a complaint about it', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'complaint', 'approved');
    }
    expect(state.complaint.autoSendEnabled).toBe(true);

    state = recordOutcome(state, 'complaint', 'complaint');
    expect(state.complaint.streak).toBe(0);
    expect(state.complaint.autoSendEnabled).toBe(false);
    expect(state.complaint.totalComplaints).toBe(1);
  });

  it('can re-earn auto-send after a demotion by building a fresh streak of 20', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'how_to', 'approved');
    }
    state = recordOutcome(state, 'how_to', 'edited'); // demoted
    expect(state.how_to.autoSendEnabled).toBe(false);

    for (let i = 0; i < AUTO_SEND_STREAK_THRESHOLD; i += 1) {
      state = recordOutcome(state, 'how_to', 'approved');
    }
    expect(state.how_to.autoSendEnabled).toBe(true);
    expect(state.how_to.totalApproved).toBe(AUTO_SEND_STREAK_THRESHOLD * 2);
  });

  it('an edit before ever reaching the threshold keeps auto-send off and resets the streak', () => {
    let state = emptyAutonomyState();
    for (let i = 0; i < 5; i += 1) {
      state = recordOutcome(state, 'quote_request', 'approved');
    }
    state = recordOutcome(state, 'quote_request', 'edited');
    expect(state.quote_request.streak).toBe(0);
    expect(state.quote_request.autoSendEnabled).toBe(false);
  });
});

describe('autonomy — load/save persistence', () => {
  let tmpDir: string;

  afterEach(() => {
    if (tmpDir) fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('round-trips state through a JSON file on disk', () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'autonomy-test-'));
    const filePath = path.join(tmpDir, 'autonomy.json');

    let state = emptyAutonomyState();
    state = recordOutcome(state, 'how_to', 'approved');
    state = recordOutcome(state, 'complaint', 'edited');
    saveAutonomyState(state, filePath);

    const loaded = loadAutonomyState(filePath);
    expect(loaded).toEqual(state);
  });

  it('returns a fresh empty state when the file does not exist', () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'autonomy-test-'));
    const filePath = path.join(tmpDir, 'does-not-exist.json');
    expect(loadAutonomyState(filePath)).toEqual(emptyAutonomyState());
  });

  it('recovers gracefully from a corrupt file instead of crashing', () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'autonomy-test-'));
    const filePath = path.join(tmpDir, 'autonomy.json');
    fs.writeFileSync(filePath, '{not valid json');
    expect(loadAutonomyState(filePath)).toEqual(emptyAutonomyState());
  });
});
