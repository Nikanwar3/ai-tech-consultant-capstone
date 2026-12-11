import { KNOWLEDGE_BRAIN_URL } from './config';
import type { Grounding } from './types';

// Thin typed wrapper over Task 1's HTTP API (see docs/task1-api-contract.md).
// We never import Task 1's Python code — only call it over fetch.

interface AskApiResponse {
  answer: string;
  confidence: number;
  sources: { title: string; url: string; snippet: string }[];
  escalated: boolean;
  escalation_id: string | null;
}

export async function askKnowledgeBrain(question: string, topK = 5): Promise<Grounding> {
  try {
    const res = await fetch(`${KNOWLEDGE_BRAIN_URL}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, top_k: topK }),
    });

    if (!res.ok) {
      return {
        answer: '',
        confidence: 0,
        sources: [],
        escalated: true,
        escalationId: null,
        unavailable: true,
      };
    }

    const data = (await res.json()) as AskApiResponse;
    return {
      answer: data.answer,
      confidence: data.confidence,
      sources: data.sources,
      escalated: data.escalated,
      escalationId: data.escalation_id,
      unavailable: false,
    };
  } catch {
    // Task 1 isn't running / unreachable — degrade gracefully rather than crash the pipeline.
    return {
      answer: '',
      confidence: 0,
      sources: [],
      escalated: true,
      escalationId: null,
      unavailable: true,
    };
  }
}
