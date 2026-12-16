import { useEffect, useState } from 'react';
import { Alert } from '@popup/components/ui/Alert';
import { Button } from '@popup/components/ui/Button';
import { Card } from '@popup/components/ui/Card';
import { Dialog } from '@popup/components/ui/Dialog';
import { TextField } from '@popup/components/ui/TextField';
import { useAppDispatch, useAppSelector } from '../hooks';
import { runSelected, selectScript } from '../store/portalSlice';
import { parseArgs } from '../utils/parseArgs';

/** Destructive scripts need `--dry-run` or an explicit confirmation (mirrors the server rule). */
export function ScriptDetail() {
  const dispatch = useAppDispatch();
  const detail = useAppSelector((s) => s.portal.detail);
  const run = useAppSelector((s) => s.portal.run);
  const [args, setArgs] = useState('');
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    setArgs(detail && detail.risk !== 'read' && detail.supports_dry_run ? '--dry-run ' : '');
    setConfirming(false);
  }, [detail?.id, detail?.risk, detail?.supports_dry_run]);

  if (!detail) return <p className="text-sm text-muted-foreground">Select a script.</p>;

  const execute = (confirm: boolean) => {
    setConfirming(false);
    dispatch(runSelected({ args: parseArgs(args), confirm }));
  };
  const isDry = parseArgs(args).includes('--dry-run');
  const blocked = detail.interactive && !isDry;
  const onRun = () => {
    if (detail.risk !== 'read' && !isDry) setConfirming(true);
    else execute(false);
  };

  return (
    <Card padding="sm">
      <h2 className="text-sm font-semibold break-all">{detail.id}</h2>
      {detail.status === 'legacy' && (
        <Alert variant="warning">
          Superseded by <code>{detail.replaced_by || 'a newer script'}</code>.
          {detail.replaced_by && (
            <Button size="sm" variant="outline" onClick={() => dispatch(selectScript(detail.replaced_by!))}>Open replacement</Button>
          )}
        </Alert>
      )}
      <pre className="my-3 whitespace-pre-wrap text-xs text-muted-foreground">{detail.doc || '(no docstring)'}</pre>
      {detail.interactive && (
        <Alert variant="warning">This script prompts on stdin and needs a terminal. Only <code>--dry-run</code> works here.</Alert>
      )}
      {!detail.has_cli && (
        <p className="text-xs text-muted-foreground">Takes no command-line arguments: edit the constants at the top of the file.</p>
      )}
      <span className="text-xs font-medium text-muted-foreground">Arguments</span>
      <TextField
        hostClassName="w-full"
        aria-label="Arguments"
        placeholder="--domain example.socrata.com"
        value={args}
        onChange={(e) => setArgs(e.target.value)}
      />
      <div className="mt-2">
        <Button size="sm" disabled={run.status === 'running' || blocked} onClick={onRun}>Run</Button>
      </div>
      {confirming && (
        <Dialog open label={detail.risk === 'destructive' ? 'Run destructive script?' : 'Run script that writes?'} onClose={() => setConfirming(false)}>
          <p className="text-sm mb-4">
            <strong>{detail.name}</strong> makes changes on the domain and is {detail.supports_dry_run ? <>running without <code>--dry-run</code></> : 'not previewable'}.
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
          <>
            <p className="text-xs text-muted-foreground">
              {run.result.timed_out ? 'timed out' : `exit ${run.result.exit_code}`}
            </p>
            {run.result.stdout && <pre className="output">{run.result.stdout}</pre>}
            {run.result.stderr && <pre className="output output-err">{run.result.stderr}</pre>}
          </>
        )}
      </div>
    </Card>
  );
}
