// Shared types used across classify/knowledgeBrain/draft/autonomy/learning/store/server.

export type EmailKind =
  | 'how_to'
  | 'new_project'
  | 'refund_request'
  | 'complaint'
  | 'quote_request'
  | 'follow_up'
  | 'spam_other';

export const ALL_KINDS: EmailKind[] = [
  'how_to',
  'new_project',
  'refund_request',
  'complaint',
  'quote_request',
  'follow_up',
  'spam_other',
];

export interface RawEmail {
  id: string;
  from: string;
  subject: string;
  body: string;
  receivedAt: string;
}

export interface Source {
  title: string;
  url: string;
  snippet: string;
}

// Normalized shape of Task 1's POST /ask response (camelCase; the wire format is snake_case).
export interface Grounding {
  answer: string;
  confidence: number;
  sources: Source[];
  escalated: boolean;
  escalationId: string | null;
  /** True when the Knowledge Brain API could not be reached at all (network/host down). */
  unavailable: boolean;
}

export interface DraftResult {
  text: string;
  /** True when no ANTHROPIC_API_KEY was available and this is a stubbed, clearly-labeled draft. */
  isPlaceholder: boolean;
  error?: string;
}

export type EmailStatus = 'pending_review' | 'auto_sent' | 'resolved';

export interface ProcessedEmail {
  email: RawEmail;
  kind: EmailKind;
  grounding?: Grounding;
  draft?: DraftResult;
  status: EmailStatus;
  /** The text that was actually sent (approved draft, edited draft, or a from-scratch reply). */
  finalText?: string;
  respondedAt?: string;
}

export type ResponseAction = 'approve' | 'edit' | 'rewrite' | 'flag_complaint';

export interface RespondRequest {
  action: ResponseAction;
  /** Required for 'edit' (the edited text) and 'rewrite' (the from-scratch reply). Unused for 'approve' / 'flag_complaint'. */
  text?: string;
}

// ---- Autonomy ----

export interface AutonomyKindState {
  streak: number;
  autoSendEnabled: boolean;
  totalApproved: number;
  totalEdited: number;
  totalRewritten: number;
  totalComplaints: number;
}

export type AutonomyState = Record<EmailKind, AutonomyKindState>;

export type AutonomyOutcome = 'approved' | 'edited' | 'rewritten' | 'complaint';

// ---- Learning storage ----

export interface AcceptedExample {
  emailId: string;
  kind: EmailKind;
  draftText: string;
  timestamp: string;
}

export interface EditRecord {
  emailId: string;
  kind: EmailKind;
  originalDraft: string;
  editedText: string;
  timestamp: string;
}

export interface RewriteRecord {
  emailId: string;
  kind: EmailKind;
  originalDraft: string;
  humanReply: string;
  timestamp: string;
}

// ---- REST API shapes (served by server.ts, consumed by public/index.html) ----

export interface EmailListItem {
  id: string;
  from: string;
  subject: string;
  receivedAt: string;
  kind: EmailKind;
  status: EmailStatus;
}

export interface EmailDetailResponse {
  id: string;
  from: string;
  subject: string;
  body: string;
  receivedAt: string;
  kind: EmailKind;
  status: EmailStatus;
  grounding: Grounding | null;
  draft: DraftResult | null;
  finalText: string | null;
  respondedAt: string | null;
}

export interface AutonomyStatusItem extends AutonomyKindState {
  kind: EmailKind;
}
