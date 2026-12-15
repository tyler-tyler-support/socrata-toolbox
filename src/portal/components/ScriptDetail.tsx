import { useEffect, useState } from 'react';
import { Alert } from '@popup/components/ui/Alert';
import { Button } from '@popup/components/ui/Button';
import { Card } from '@popup/components/ui/Card';
import { Dialog } from '@popup/components/ui/Dialog';
import { TextField } from '@popup/components/ui/TextField';
import { useAppDispatch, useAppSelector } from '../hooks';
import { runSelected } from '../store/portalSlice';
import { parseArgs } from '../utils/parseArgs';

/** Destructive scripts need `--dry-run` or an explicit confirmation (mirrors the server rule). */
export function ScriptDetail() {
  const dispatch = useAppDispatch();
  const detail = useAppSelector((s) => s.portal.detail);
  const run = useAppSelector((s) => s.portal.run);
  const [args, setArgs] = useState('');
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    setArgs(detail?.destructive ? '--dry-run ' : '');
    setConfirming(false);
  }, [detail?.id, detail?.destructive]);

  if (!detail) return <p className="text-sm text-muted-foreground">Select a script.</p>;

  const execute = (confirm: boolean) => {
    setConfirming(false);
    dispatch(runSelected({ args: parseArgs(args), confirm }));
  };
  const onRun = () => {
    if (detail.destructive && !parseArgs(args).includes('--dry-run')) setConfirming(true);
    else execute(false);
  };

  return (
    <Card padding="sm">
      <h2 className="text-sm font-semibold break-all">{detail.id}</h2>
      <pre className="my-3 whitespace-pre-wrap text-xs text-muted-foreground">{detail.doc || '(no docstring)'}</pre>
      <span className="text-xs font-medium text-muted-foreground">Arguments</span>
      <TextField
        hostClassName="w-full"
        aria-label="Arguments"
        placeholder="--domain example.socrata.com"
        value={args}
        onChange={(e) => setArgs(e.target.value)}
      />
      <div className="mt-2">
        <Button size="sm" disabled={run.status === 'running'} onClick={onRun}>Run</Button>
      </div>
      {confirming && (
        <Dialog open label="Run destructive script?" onClose={() => setConfirming(false)}>
          <p className="text-sm mb-4">
            <strong>{detail.name}</strong> makes changes on the domain and is running without <code>--dry-run</code>.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setConfirming(false)}>Cancel</Button>
            <Button variant="destructive" onClick={() => execute(true)}>Run anyway</Button>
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
