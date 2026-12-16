export interface ParsedRequest {
  method: string;
  url: string;
  /** HTTP status, or null for a dry-run preview. */
  status: number | null;
}

/** Reads the first line printed by api-troubleshooter.py: `DRY RUN: M url` or `M url -> status`. */
export function parseRequestLine(stdout: string): ParsedRequest | null {
  const first = stdout.split('\n', 1)[0];
  const dry = first.match(/^DRY RUN: (\w+) (\S+)$/);
  if (dry) return { method: dry[1], url: dry[2], status: null };
  const sent = first.match(/^(\w+) (\S+) -> (\d{3})$/);
  return sent ? { method: sent[1], url: sent[2], status: Number(sent[3]) } : null;
}

/** curl for a request; credentials stay as env-var references, never real values. */
export function toCurl({ method, url }: ParsedRequest): string {
  return `curl -X ${method} '${url}' -H "Cookie: $SOCRATA_COOKIE" -H "X-CSRF-Token: $SOCRATA_CSRF"`;
}
