export interface ScriptSummary {
  id: string;
  name: string;
  area: string;
  category: string;
  subcategory: string;
  workflows: string[];
  summary: string;
  language: string;
  destructive: boolean;
  risk: 'read' | 'write' | 'destructive';
  supports_dry_run: boolean;
  no_confirm_flag: boolean;
  interactive: boolean;
  has_cli: boolean;
  method?: string;
  url?: string;
  docs?: string[];
  params?: string[];
  auth?: string[];
  flags?: string[];
  title?: string;
  status?: 'active' | 'legacy' | 'helper';
  replaced_by?: string;
}

export interface ScriptDetail extends ScriptSummary {
  doc: string;
  readme?: string;
}

export interface RunResult {
  exit_code: number | null;
  stdout: string;
  stderr: string;
  timed_out: boolean;
}

export const SESSION_KEYS = ['SOCRATA_COOKIE', 'SOCRATA_CSRF', 'API_KEY', 'API_SECRET'] as const;
export type SessionKey = (typeof SESSION_KEYS)[number];
export type SessionState = Record<SessionKey, boolean>;

export interface DocEntry {
  name: string;
}

export interface Workflow {
  id: string;
  kind?: 'workflow' | 'troubleshoot';
  name: string;
  description: string;
  categories: string[];
  steps: { id: string; label: string }[];
}
