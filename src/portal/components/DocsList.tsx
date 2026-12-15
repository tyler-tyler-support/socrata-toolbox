import { useEffect, useState } from 'react';
import { Alert } from '@popup/components/ui/Alert';
import { Card } from '@popup/components/ui/Card';
import { api } from '../api';
import type { DocEntry } from '../types';

export function DocsList() {
  const [docs, setDocs] = useState<DocEntry[]>([]);
  const [error, setError] = useState<string>();

  useEffect(() => {
    api.listDocs().then(setDocs).catch((e: Error) => setError(e.message));
  }, []);

  return (
    <Card padding="sm">
      <h2 className="text-sm font-semibold mb-2">Reference docs</h2>
      {error && <Alert variant="error">{error}</Alert>}
      <ul className="flex flex-col gap-1 text-sm">
        {docs.map((d) => (
          <li key={d.name}>
            <a className="text-primary underline" href={`/docs/${encodeURIComponent(d.name)}`} target="_blank" rel="noreferrer">
              {d.name}
            </a>
          </li>
        ))}
      </ul>
    </Card>
  );
}
