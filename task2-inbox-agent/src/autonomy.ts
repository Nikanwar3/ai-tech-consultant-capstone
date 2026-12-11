import fs from 'node:fs';
import path from 'node:path';
import { AUTO_SEND_STREAK_THRESHOLD, DATA_DIR } from './config';
import { ALL_KINDS } from './types';
import type { AutonomyKindState, AutonomyOutcome, AutonomyState, EmailKind } from './types';

export { AUTO_SEND_STREAK_THRESHOLD };

// AUTONOMY RULE (promotion/demotion), per email "kind":
//
// PROMOTION: each kind tracks a streak = consecutive drafts of that kind that were sent
// with NO human edits (either a human approved the draft as-is, or it was already
// auto-sent). Once streak >= AUTO_SEND_STREAK_THRESHOLD (20), autoSendEnabled flips to
// true for that kind: future drafts of that kind can be sent without human review.
//
// DEMOTION: ANY of the following resets streak to 0 and immediately flips
// autoSendEnabled back to false, regardless of how high the streak was:
//   - a human edits a draft before sending ("edited")
//   - a human writes their own reply from scratch, ignoring the draft ("rewritten") —
//     this is the strongest signal that classification or the whole approach was wrong
//   - a human (or the customer) flags a complaint about a draft that was sent,
//     including one that was auto-sent ("complaint")
//
// The state is a plain, inspectable JSON object (data/autonomy.json) — a human can open
// it and see exactly why a kind is or isn't currently allowed to auto-send.

export const AUTONOMY_FILE = path.join(DATA_DIR, 'autonomy.json');

export function emptyKindState(): AutonomyKindState {
  return {
    streak: 0,
    autoSendEnabled: false,
    totalApproved: 0,
    totalEdited: 0,
    totalRewritten: 0,
    totalComplaints: 0,
  };
}

export function emptyAutonomyState(): AutonomyState {
  const state = {} as AutonomyState;
  for (const kind of ALL_KINDS) {
    state[kind] = emptyKindState();
  }
  return state;
}

// Pure function: given the current state, a kind, and what happened to a draft of that
// kind, returns the NEW state. No I/O — this is what the unit tests exercise directly.
export function recordOutcome(state: AutonomyState, kind: EmailKind, outcome: AutonomyOutcome): AutonomyState {
  const prev = state[kind] ?? emptyKindState();
  let next: AutonomyKindState;

  switch (outcome) {
    case 'approved': {
      const streak = prev.streak + 1;
      next = {
        ...prev,
        streak,
        totalApproved: prev.totalApproved + 1,
        autoSendEnabled: prev.autoSendEnabled || streak >= AUTO_SEND_STREAK_THRESHOLD,
      };
      break;
    }
    case 'edited':
      next = { ...prev, streak: 0, autoSendEnabled: false, totalEdited: prev.totalEdited + 1 };
      break;
    case 'rewritten':
      next = { ...prev, streak: 0, autoSendEnabled: false, totalRewritten: prev.totalRewritten + 1 };
      break;
    case 'complaint':
      next = { ...prev, streak: 0, autoSendEnabled: false, totalComplaints: prev.totalComplaints + 1 };
      break;
  }

  return { ...state, [kind]: next };
}

export function loadAutonomyState(filePath: string = AUTONOMY_FILE): AutonomyState {
  if (!fs.existsSync(filePath)) {
    return emptyAutonomyState();
  }
  try {
    const raw = JSON.parse(fs.readFileSync(filePath, 'utf-8')) as Partial<AutonomyState>;
    const state = emptyAutonomyState();
    for (const kind of ALL_KINDS) {
      const stored = raw[kind];
      if (stored) state[kind] = { ...emptyKindState(), ...stored };
    }
    return state;
  } catch {
    // Corrupt or partially-written file — don't crash startup; start fresh.
    return emptyAutonomyState();
  }
}

export function saveAutonomyState(state: AutonomyState, filePath: string = AUTONOMY_FILE): void {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, JSON.stringify(state, null, 2));
}
