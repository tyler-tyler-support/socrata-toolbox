import type { DocEntry, RunResult, ScriptDetail, ScriptSummary, SessionKey, SessionState, Workflow } from './types';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((body as { error?: string }).error ?? `Request failed (${res.status})`);
  return body as T;
}

const json = (method: string, data: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(data),
});

export const api = {
  listScripts: () => request<ScriptSummary[]>('/api/scripts', undefined),
  listWorkflows: () => request<Workflow[]>('/api/workflows'),
  getScript: (id: string) => request<ScriptDetail>(`/api/scripts/${id}`),
  runScript: (id: string, args: string[], confirm: boolean) =>
    request<RunResult>('/api/run', json('POST', { id, args, confirm })),
  getSession: () => request<SessionState>('/api/session'),
  saveSession: (values: Partial<Record<SessionKey, string>>) =>
    request<SessionState>('/api/session', json('POST', values)),
  importBrowserSession: (domain: string, browser: string) =>
    request<SessionState>('/api/session/browser', json('POST', { domain, browser })),
  clearSession: () => request<SessionState>('/api/session', { method: 'DELETE' }),
  listDocs: () => request<DocEntry[]>('/api/docs'),
};
