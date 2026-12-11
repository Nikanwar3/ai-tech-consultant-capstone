import type { EmailKind, RawEmail } from './types';

// Pure, deterministic, keyword-based classifier — no network and no LLM call, so it is
// cheap to run on every incoming email and trivial to unit test. Each kind has a list of
// phrases; the kind whose phrases match the most times wins. Earlier rules in the list
// win ties, which lets us put the highest-signal/most-specific kinds first.

interface KeywordRule {
  kind: EmailKind;
  phrases: string[];
}

const RULES: KeywordRule[] = [
  {
    kind: 'spam_other',
    phrases: [
      'click here now',
      'viagra',
      'lottery',
      'you have won',
      'you have been selected',
      'work from home',
      'crypto investment',
      'nigerian prince',
      'congratulations you',
      'act now',
      'risk free',
      'limited time offer',
      'make money fast',
      'wire transfer fee',
      'claim your prize',
    ],
  },
  {
    kind: 'refund_request',
    phrases: [
      'refund',
      'money back',
      'reimburse',
      'chargeback',
      'cancel my subscription',
      'cancel my account',
      'want my money',
      'charged me',
      'billed me',
      'overcharged',
    ],
  },
  {
    kind: 'complaint',
    phrases: [
      'terrible',
      'awful',
      'unacceptable',
      'furious',
      'ridiculous',
      'worst experience',
      'very disappointed',
      'disappointed',
      'outrageous',
      'this is not okay',
      'completely broken',
      'fed up',
      'done with this',
      'no one responds',
      'still not fixed',
    ],
  },
  {
    kind: 'quote_request',
    phrases: [
      'quote',
      'pricing for',
      'how much would it cost',
      'how much does it cost',
      'price for',
      'get a proposal',
      'send me a proposal',
      'ballpark figure',
      'estimate for',
      'what would it cost',
    ],
  },
  {
    kind: 'new_project',
    phrases: [
      'build us a',
      'build me a',
      'new website',
      'launch a new',
      'start a new project',
      'looking to build',
      'interested in building',
      'new membership site',
      'want to create a directory',
      'set up a new site',
      'kick off a new',
    ],
  },
  {
    kind: 'follow_up',
    phrases: [
      'following up',
      'follow up on',
      'checking in',
      'any update',
      "haven't heard back",
      'havent heard back',
      'still waiting',
      'circling back',
      'as discussed last',
      'wanted to check the status',
      'per my last email',
    ],
  },
  {
    kind: 'how_to',
    phrases: [
      'how do i',
      'how can i',
      'how to',
      'where do i find',
      'where is the setting',
      'can you explain how',
      'what is the best way to',
      'is there a way to',
      'could you walk me through',
    ],
  },
];

function normalize(text: string): string {
  return text.toLowerCase().replace(/\s+/g, ' ');
}

function countMatches(haystack: string, phrases: string[]): number {
  let count = 0;
  for (const phrase of phrases) {
    if (haystack.includes(phrase)) count += 1;
  }
  return count;
}

export function classifyEmail(email: Pick<RawEmail, 'subject' | 'body'>): EmailKind {
  const haystack = normalize(`${email.subject} ${email.body}`);

  let bestKind: EmailKind = 'how_to'; // safe default: treat unclassified mail as a question needing a human-reviewed answer
  let bestScore = 0;

  for (const rule of RULES) {
    const score = countMatches(haystack, rule.phrases);
    if (score > bestScore) {
      bestScore = score;
      bestKind = rule.kind;
    }
  }

  return bestKind;
}
