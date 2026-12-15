import { useEffect, useState } from 'react';
import { Alert } from '@popup/components/ui/Alert';
import { Button } from '@popup/components/ui/Button';
import { Dialog } from '@popup/components/ui/Dialog';
import { SelectField } from '@popup/components/ui/SelectField';
import { TextField } from '@popup/components/ui/TextField';
import { useAppDispatch, useAppSelector } from '../hooks';
import { clearSession, fetchSession, importBrowserSession, saveSession } from '../store/sessionSlice';
import { SESSION_KEYS, type SessionKey } from '../types';

const BROWSERS = ['chrome', 'firefox', 'safari', 'edge', 'brave'];

const blank = (): Record<SessionKey, string> => ({ SOCRATA_COOKIE: '', SOCRATA_CSRF: '', API_KEY: '', API_SECRET: '' });

/** Header control. Credentials live in server memory only; the inputs are wiped as soon as they are saved. */
export function SessionPanel() {
  const dispatch = useAppDispatch();
  const state = useAppSelector((s) => s.session.state);
  const [values, setValues] = useState(blank);
  const [open, setOpen] = useState(false);
  const [domain, setDomain] = useState('');
  const [browser, setBrowser] = useState('chrome');
  const [importError, setImportError] = useState<string | undefined>();
  const setCount = SESSION_KEYS.filter((k) => state[k]).length;

  // Poll so a login pushed by the browser extension shows up without reopening anything.
  useEffect(() => {
    dispatch(fetchSession());
    const timer = setInterval(() => dispatch(fetchSession()), 5000);
    return () => clearInterval(timer);
  }, [dispatch]);

  const save = async () => {
    await dispatch(saveSession(values));
    setValues(blank());
  };

  const importFromBrowser = async () => {
    setImportError(undefined);
    try {
      await dispatch(importBrowserSession({ domain: domain.trim(), browser })).unwrap();
    } catch (e) {
      setImportError((e as Error).message);
    }
  };

  return (
    <>
      <Button size="sm" variant={setCount > 0 ? 'secondary' : 'outline'} onClick={() => setOpen(true)}>
        Credentials {setCount}/{SESSION_KEYS.length}
      </Button>
      {open && (
        <Dialog open label="Session credentials" onClose={() => setOpen(false)}>
          <p className="text-xs text-muted-foreground mb-3">Server memory only; cleared on restart. Passed to scripts as env vars.</p>
          <p className="text-xs mb-3">
            <strong>Automatic, no prompts:</strong> the Nacho Request Monitor extension sends the login from your open Socrata tabs here.
            This status updates by itself.
          </p>
          <div className="flex flex-col gap-1 mb-4">
            <span className="text-xs font-medium text-muted-foreground">Or read one browser&apos;s cookie store (macOS asks for keychain access)</span>
            <div className="flex gap-2 items-center">
              <SelectField aria-label="Browser" value={browser} onChange={(e) => setBrowser(e.target.value)}>
                {BROWSERS.map((b) => <option key={b} value={b}>{b[0].toUpperCase() + b.slice(1)}</option>)}
              </SelectField>
              <TextField hostClassName="flex-1" aria-label="Browser domain" placeholder="data.example.gov" value={domain} onChange={(e) => setDomain(e.target.value)} />
              <Button size="sm" disabled={!domain.trim()} onClick={importFromBrowser}>Import from browser</Button>
            </div>
            {importError && <Alert variant="error">{importError}</Alert>}
            <span className="text-[11px] text-muted-foreground">Reads _frontend_session and socrata-csrf-token for that domain; you may get a keychain prompt.</span>
          </div>
          <div className="flex flex-col gap-3">
            {SESSION_KEYS.map((key) => (
              <div key={key} className="flex flex-col gap-1">
                <span className="text-xs font-medium text-muted-foreground">
                  {key} · {state[key] ? 'set' : 'not set'}
                </span>
                <TextField
                  hostClassName="w-full"
                  aria-label={key}
                  type="password"
                  autoComplete="off"
                  value={values[key]}
                  onChange={(e) => setValues((v) => ({ ...v, [key]: e.target.value }))}
                />
              </div>
            ))}
          </div>
          <div className="flex justify-end gap-2 mt-4">
            <Button size="sm" variant="outline" onClick={() => dispatch(clearSession())}>Clear all</Button>
            <Button size="sm" onClick={save}>Save</Button>
            <Button size="sm" variant="ghost" onClick={() => setOpen(false)}>Close</Button>
          </div>
        </Dialog>
      )}
    </>
  );
}
