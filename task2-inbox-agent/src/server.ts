import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { PORT, PUBLIC_DIR } from './config';
import { InboxStore, toDetailResponse } from './store';
import type { ResponseAction } from './types';

// Minimal REST API (plain node:http, no framework) + static file serving for the
// single-page UI in public/index.html. See README.md for the endpoint list.

const store = new InboxStore();

function sendJson(res: http.ServerResponse, status: number, data: unknown): void {
  const body = JSON.stringify(data);
  res.writeHead(status, { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) });
  res.end(body);
}

function readJsonBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk: Buffer) => {
      raw += chunk.toString('utf-8');
    });
    req.on('end', () => {
      if (!raw) return resolve({});
      try {
        resolve(JSON.parse(raw) as Record<string, unknown>);
      } catch (err) {
        reject(err);
      }
    });
    req.on('error', reject);
  });
}

const MIME_TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
};

function serveStatic(res: http.ServerResponse, requestedPath: string): void {
  const relative = requestedPath === '/' ? 'index.html' : requestedPath.slice(1);
  const filePath = path.join(PUBLIC_DIR, relative);

  // Guard against path traversal escaping the public/ directory.
  if (!filePath.startsWith(PUBLIC_DIR)) {
    sendJson(res, 403, { error: 'forbidden' });
    return;
  }

  fs.readFile(filePath, (err, contents) => {
    if (err) {
      sendJson(res, 404, { error: 'not found' });
      return;
    }
    const ext = path.extname(filePath);
    res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] ?? 'application/octet-stream' });
    res.end(contents);
  });
}

const server = http.createServer((req, res) => {
  void (async () => {
    try {
      const url = new URL(req.url ?? '/', 'http://localhost');
      const { pathname } = url;

      if (req.method === 'GET' && pathname === '/api/emails') {
        sendJson(res, 200, store.listEmails());
        return;
      }

      const draftMatch = pathname.match(/^\/api\/emails\/([^/]+)\/draft$/);
      if (req.method === 'GET' && draftMatch) {
        const id = draftMatch[1] as string;
        const entry = await store.getOrCreateDraft(id);
        if (!entry) {
          sendJson(res, 404, { error: `no email with id ${id}` });
          return;
        }
        sendJson(res, 200, toDetailResponse(entry));
        return;
      }

      const respondMatch = pathname.match(/^\/api\/emails\/([^/]+)\/respond$/);
      if (req.method === 'POST' && respondMatch) {
        const id = respondMatch[1] as string;
        const body = await readJsonBody(req);
        const action = body.action as ResponseAction | undefined;
        if (!action || !['approve', 'edit', 'rewrite', 'flag_complaint'].includes(action)) {
          sendJson(res, 400, { error: 'action must be one of approve | edit | rewrite | flag_complaint' });
          return;
        }
        const entry = store.respond(id, action, typeof body.text === 'string' ? body.text : undefined);
        if (!entry) {
          sendJson(res, 404, { error: `no email with id ${id}` });
          return;
        }
        sendJson(res, 200, toDetailResponse(entry));
        return;
      }

      if (req.method === 'GET' && pathname === '/api/autonomy') {
        sendJson(res, 200, store.getAutonomyStatus());
        return;
      }

      if (req.method === 'GET') {
        serveStatic(res, pathname);
        return;
      }

      sendJson(res, 404, { error: 'not found' });
    } catch (err) {
      sendJson(res, 500, { error: 'internal error', detail: err instanceof Error ? err.message : String(err) });
    }
  })();
});

server.listen(PORT, () => {
  console.log(`Inbox agent listening on http://localhost:${PORT}`);
});
