import { useEffect, useState } from 'react';
import { Alert } from '@popup/components/ui/Alert';
import { Button } from '@popup/components/ui/Button';
import { Card } from '@popup/components/ui/Card';
import { Disclosure } from '@popup/components/ui/Disclosure';
import { Dialog } from '@popup/components/ui/Dialog';
import { Tabs } from '@popup/components/ui/Tabs';
import { ResultView } from './ResultView';
import { TextField } from '@popup/components/ui/TextField';
import { useAppDispatch, useAppSelector } from '../hooks';
import { runSelected, selectScript, setActiveStep } from '../store/portalSlice';
import { parseArgs } from '../utils/parseArgs';

const MODES = [
  { value: 'preview', label: 'Preview' },
  { value: 'execute', label: 'Execute' },
];

/**
 * Endpoints get one labeled field per URL placeholder; scripts keep a free-text args box.
 * Writes and destructive items default to Preview (`--dry-run`); Execute asks for confirmation (mirrors the server rule).
 */
export function ScriptDetail() {
  const dispatch = useAppDispatch();
  const detail = useAppSelector((s) => s.portal.detail);
  const run = useAppSelector((s) => s.portal.run);
  const ctx = useAppSelector((s) => s.portal.context);
  const workflows = useAppSelector((s) => s.portal.workflows);
  const activeStep = useAppSelector((s) => s.portal.activeStep);
  const session = useAppSelector((s) => s.session.state);
  const [args, setArgs] = useState('');
  const [params, setParams] = useState<Record<string, string>>({});
  const [mode, setMode] = useState('execute');
  const [confirming, setConfirming] = useState(false);
  const [readmeOpen, setReadmeOpen] = useState(false);

  const risky = !!detail && detail.risk !== 'read';
  const previewable = !!detail && detail.supports_dry_run;

  useEffect(() => {
    if (!detail) return;
    setArgs('');
    setParams(Object.fromEntries((detail.params ?? []).map((p) => [p, p === '4x4' ? ctx.fourByFour : ''])));
    setMode(risky && previewable ? 'preview' : 'execute');
    setConfirming(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detail?.id]);

  // keep the 4x4 field following the shared context until the user types their own
  useEffect(() => {
    setParams((p) => ('4x4' in p ? { ...p, '4x4': ctx.fourByFour } : p));
  }, [ctx.fourByFour]);

  const wf = activeStep && workflows.find((w) => w.id === activeStep.workflowId);
  const goStep = (index: number) => {
    if (!wf) return;
    dispatch(setActiveStep({ workflowId: wf.id, index }));
    dispatch(selectScript(wf.steps[index].id));
  };

  if (!detail) return <p className="text-sm text-muted-foreground">Select a script.</p>;

  const isEndpoint = detail.language === 'endpoint';
  const userArgs = parseArgs(args);
  const preview = previewable && mode === 'preview';
  const missing = isEndpoint ? [...(ctx.domain ? [] : ['domain']), ...(detail.params ?? []).filter((p) => !params[p]?.trim())] : [];

  const finalArgs = (): string[] => {
    const out = isEndpoint
      ? ['--domain', ctx.domain, ...(detail.params ?? []).flatMap((p) => ['--param', `${p}=${(params[p] ?? '').trim()}`])]
      : [...userArgs, ...(detail.flags?.includes('--domain') && ctx.domain && !userArgs.includes('--domain') ? ['--domain', ctx.domain] : [])];
    return preview && risky && !out.includes('--dry-run') ? [...out, '--dry-run'] : out;
  };
  const dry = finalArgs().includes('--dry-run');
  const blocked = (detail.interactive && !dry) || missing.length > 0;

  const execute = (confirm: boolean) => {
    setConfirming(false);
    dispatch(runSelected({ args: finalArgs(), confirm }));
  };
  const onRun = () => (risky && !dry ? setConfirming(true) : execute(false));

  return (
    <Card padding="sm">
      {wf && activeStep && (
        <div className="flex items-center gap-2 mb-2">
          <span className="text-xs text-muted-foreground">{wf.name}: step {activeStep.index + 1} of {wf.steps.length}</span>
          <Button size="sm" variant="outline" disabled={activeStep.index === 0} onClick={() => goStep(activeStep.index - 1)}>Back</Button>
          <Button size="sm" variant="outline" disabled={activeStep.index >= wf.steps.length - 1} onClick={() => goStep(activeStep.index + 1)}>Next</Button>
        </div>
      )}
      <h2 className="text-sm font-semibold">{detail.title ?? detail.name}</h2>
      <p className="text-[11px] text-muted-foreground break-all">{detail.id}</p>
      {detail.status === 'legacy' && (
        <Alert variant="warning">
          Superseded by <code>{detail.replaced_by || 'a newer script'}</code>.
          {detail.replaced_by && (
            <Button size="sm" variant="outline" onClick={() => dispatch(selectScript(detail.replaced_by!))}>Open replacement</Button>
          )}
        </Alert>
      )}
      <pre className="my-3 whitespace-pre-wrap text-xs text-muted-foreground">{detail.doc || '(no docstring)'}</pre>
      {(detail.docs?.length ?? 0) > 0 && (
        <p className="text-xs mb-2">
          Reference:{' '}
          {detail.docs!.map((d) => (
            <a key={d} className="text-primary underline mr-2" href={`/docs/${encodeURIComponent(d)}`} target="_blank" rel="noreferrer">{d}</a>
          ))}
        </p>
      )}
      {detail.readme && (
        <Disclosure open={readmeOpen} onToggle={() => setReadmeOpen(!readmeOpen)} header={<span className="text-xs font-semibold">Folder README</span>}>
          <pre className="whitespace-pre-wrap text-xs text-muted-foreground">{detail.readme}</pre>
        </Disclosure>
      )}
      {(detail.auth?.length ?? 0) > 0 && !detail.auth!.some((k) => session[k as keyof typeof session]) && (
        <Alert variant="warning">Needs credentials ({detail.auth!.join(' or ')}): set them in the Credentials menu.</Alert>
      )}
      {detail.interactive && (
        <Alert variant="warning">This script prompts on stdin and needs a terminal. Only <code>--dry-run</code> works here.</Alert>
      )}
      {isEndpoint ? (
        <div className="flex flex-col gap-2">
          {(detail.params ?? []).map((p) => (
            <label key={p} className="flex flex-col gap-1">
              <span className="text-xs font-medium text-muted-foreground">{p}</span>
              <TextField hostClassName="w-full" aria-label={p} value={params[p] ?? ''} onChange={(e) => setParams({ ...params, [p]: e.target.value })} />
            </label>
          ))}
          {!ctx.domain && <p className="text-xs text-muted-foreground">Set the domain in the header bar.</p>}
        </div>
      ) : (
        <>
          {!detail.has_cli && (
            <p className="text-xs text-muted-foreground">Takes no command-line arguments: edit the constants at the top of the file.</p>
          )}
          <span className="text-xs font-medium text-muted-foreground">Arguments</span>
          <TextField
            hostClassName="w-full"
            aria-label="Arguments"
            placeholder={detail.flags?.length ? detail.flags.join(' ') : '--domain example.socrata.com'}
            value={args}
            onChange={(e) => setArgs(e.target.value)}
          />
        </>
      )}
      <div className="mt-2 flex items-center gap-3">
        {risky && previewable && <Tabs value={mode} onValueChange={setMode} items={MODES} />}
        <Button size="sm" disabled={run.status === 'running' || blocked} onClick={onRun}>Run</Button>
      </div>
      {confirming && (
        <Dialog open label={detail.risk === 'destructive' ? 'Run destructive script?' : 'Run script that writes?'} onClose={() => setConfirming(false)}>
          <p className="text-sm mb-4">
            <strong>{detail.title ?? detail.name}</strong> makes changes on the domain{previewable ? ' and is running for real, not as a preview' : ' and cannot be previewed'}.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setConfirming(false)}>Cancel</Button>
            <Button variant={detail.risk === 'destructive' ? 'destructive' : 'default'} onClick={() => execute(true)}>Run anyway</Button>
          </div>
        </Dialog>
      )}
      <div className="mt-3">
        {run.status === 'running' && <p className="text-sm">Running…</p>}
        {run.status === 'error' && <Alert variant="error">{run.error}</Alert>}
        {run.status === 'done' && run.result && (
          <ResultView result={run.result} endpoint={isEndpoint} />
        )}
      </div>
    </Card>
  );
}
