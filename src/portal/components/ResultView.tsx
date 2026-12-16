import { Badge } from '@popup/components/ui/Badge';
import { Button } from '@popup/components/ui/Button';
import type { RunResult } from '../types';
import { parseRequestLine, toCurl } from '../utils/parseRequestLine';

const copy = (text: string) => navigator.clipboard?.writeText(text);

export function ResultView({ result, endpoint }: { result: RunResult; endpoint: boolean }) {
  const req = endpoint ? parseRequestLine(result.stdout) : null;
  const ok = !result.timed_out && result.exit_code === 0;
  return (
    <>
      <div className="flex items-center gap-2 flex-wrap">
        <Badge variant={ok ? 'success' : 'destructive'}>{result.timed_out ? 'timed out' : `exit ${result.exit_code}`}</Badge>
        {req && <Badge variant={req.status === null ? 'secondary' : req.status < 400 ? 'success' : 'destructive'}>{req.status === null ? 'Preview' : `HTTP ${req.status}`}</Badge>}
        {result.stdout && <Button size="sm" variant="outline" onClick={() => copy(result.stdout)}>Copy output</Button>}
        {req && <Button size="sm" variant="outline" onClick={() => copy(toCurl(req))}>Copy as curl</Button>}
      </div>
      {result.stdout && <pre className="output">{result.stdout}</pre>}
      {result.stderr && <pre className="output output-err">{result.stderr}</pre>}
    </>
  );
}
