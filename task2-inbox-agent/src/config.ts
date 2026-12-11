import 'dotenv/config';
import path from 'node:path';

export const PORT = Number(process.env.PORT ?? 3000);

export const KNOWLEDGE_BRAIN_URL = process.env.KNOWLEDGE_BRAIN_URL ?? 'http://localhost:8000';

export const ANTHROPIC_API_KEY = process.env.ANTHROPIC_API_KEY ?? '';

export const ANTHROPIC_MODEL = process.env.ANTHROPIC_MODEL ?? 'claude-opus-5';

// Paths are resolved from the current working directory rather than __dirname so the
// same code behaves identically whether run via `tsx`, the compiled `dist/`, or a test
// runner — all of which are invoked with this package's root as cwd.
export const DATA_DIR = path.join(process.cwd(), 'data');
export const PUBLIC_DIR = path.join(process.cwd(), 'public');
export const SAMPLE_EMAILS_FILE = path.join(process.cwd(), 'src', 'emails', 'sample_emails.json');

// See src/autonomy.ts for the promotion/demotion rule this threshold drives.
export const AUTO_SEND_STREAK_THRESHOLD = 20;
