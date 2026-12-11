import fs from 'node:fs';
import { askKnowledgeBrain } from './knowledgeBrain';
import { classifyEmail } from './classify';
import { draftReply } from './draft';
import { loadAutonomyState, recordOutcome, saveAutonomyState } from './autonomy';
import { getFewShotExamples, recordApproved, recordEdited, recordRewritten } from './learning';
import { ALL_KINDS } from './types';
import { SAMPLE_EMAILS_FILE as SAMPLE_EMAILS_PATH } from './config';
import type {
  AutonomyState,
  AutonomyStatusItem,
  EmailDetailResponse,
  EmailListItem,
  ProcessedEmail,
  RawEmail,
  ResponseAction,
} from './types';

function loadSampleEmails(): RawEmail[] {
  const raw = fs.readFileSync(SAMPLE_EMAILS_PATH, 'utf-8');
  return JSON.parse(raw) as RawEmail[];
}

function buildQuestion(email: RawEmail): string {
  return `${email.subject}\n\n${email.body}`;
}

// In-memory inbox: classifies every sample email up front (cheap, pure), but only
// generates a grounding + draft lazily on first view of a given email — keeps the demo
// fast to start and avoids hammering the Knowledge Brain / Anthropic API for emails
// nobody has opened yet.
export class InboxStore {
  private entries = new Map<string, ProcessedEmail>();
  private autonomy: AutonomyState;

  constructor() {
    this.autonomy = loadAutonomyState();
    for (const email of loadSampleEmails()) {
      this.entries.set(email.id, {
        email,
        kind: classifyEmail(email),
        status: 'pending_review',
      });
    }
  }

  listEmails(): EmailListItem[] {
    return [...this.entries.values()]
      .sort((a, b) => b.email.receivedAt.localeCompare(a.email.receivedAt))
      .map((entry) => ({
        id: entry.email.id,
        from: entry.email.from,
        subject: entry.email.subject,
        receivedAt: entry.email.receivedAt,
        kind: entry.kind,
        status: entry.status,
      }));
  }

  async getOrCreateDraft(id: string): Promise<ProcessedEmail | undefined> {
    const entry = this.entries.get(id);
    if (!entry) return undefined;
    if (entry.draft) return entry;

    const grounding = await askKnowledgeBrain(buildQuestion(entry.email));
    const fewShotExamples = getFewShotExamples(entry.kind);
    const draft = await draftReply({ email: entry.email, kind: entry.kind, grounding, fewShotExamples });

    entry.grounding = grounding;
    entry.draft = draft;

    if (this.autonomy[entry.kind].autoSendEnabled) {
      // This kind has earned trust — send without waiting for a human. Still counts as
      // an "approved" outcome for streak purposes (no edit happened), and we still bank
      // it as a good-tone example since nothing about it was corrected.
      const now = new Date().toISOString();
      entry.status = 'auto_sent';
      entry.finalText = draft.text;
      entry.respondedAt = now;
      recordApproved({ emailId: entry.email.id, kind: entry.kind, draftText: draft.text, timestamp: now });
      this.autonomy = recordOutcome(this.autonomy, entry.kind, 'approved');
      saveAutonomyState(this.autonomy);
    }

    return entry;
  }

  respond(id: string, action: ResponseAction, text?: string): ProcessedEmail | undefined {
    const entry = this.entries.get(id);
    if (!entry) return undefined;

    const now = new Date().toISOString();
    const draftText = entry.draft?.text ?? '';

    switch (action) {
      case 'approve':
        entry.finalText = draftText;
        recordApproved({ emailId: entry.email.id, kind: entry.kind, draftText, timestamp: now });
        this.autonomy = recordOutcome(this.autonomy, entry.kind, 'approved');
        entry.status = 'resolved';
        break;
      case 'edit':
        entry.finalText = text ?? draftText;
        recordEdited({ emailId: entry.email.id, kind: entry.kind, originalDraft: draftText, editedText: entry.finalText, timestamp: now });
        this.autonomy = recordOutcome(this.autonomy, entry.kind, 'edited');
        entry.status = 'resolved';
        break;
      case 'rewrite':
        entry.finalText = text ?? '';
        recordRewritten({ emailId: entry.email.id, kind: entry.kind, originalDraft: draftText, humanReply: entry.finalText, timestamp: now });
        this.autonomy = recordOutcome(this.autonomy, entry.kind, 'rewritten');
        entry.status = 'resolved';
        break;
      case 'flag_complaint':
        // Demotes the kind without changing what was already sent — used to report a
        // problem with an auto-sent (or already-approved) email after the fact.
        this.autonomy = recordOutcome(this.autonomy, entry.kind, 'complaint');
        entry.status = 'resolved';
        break;
    }

    entry.respondedAt = now;
    saveAutonomyState(this.autonomy);
    return entry;
  }

  getAutonomyStatus(): AutonomyStatusItem[] {
    return ALL_KINDS.map((kind) => ({ kind, ...this.autonomy[kind] }));
  }
}

export function toDetailResponse(entry: ProcessedEmail): EmailDetailResponse {
  return {
    id: entry.email.id,
    from: entry.email.from,
    subject: entry.email.subject,
    body: entry.email.body,
    receivedAt: entry.email.receivedAt,
    kind: entry.kind,
    status: entry.status,
    grounding: entry.grounding ?? null,
    draft: entry.draft ?? null,
    finalText: entry.finalText ?? null,
    respondedAt: entry.respondedAt ?? null,
  };
}
