import { useEffect, useState } from 'react';
import { Alert } from '@popup/components/ui/Alert';
import { Tabs } from '@popup/components/ui/Tabs';
import { ContextBar } from './components/ContextBar';
import { DocsList } from './components/DocsList';
import { ScriptDetail } from './components/ScriptDetail';
import { ScriptList } from './components/ScriptList';
import { SessionPanel } from './components/SessionPanel';
import { useAppDispatch, useAppSelector } from './hooks';
import { fetchScripts, fetchWorkflows } from './store/portalSlice';

const TABS = [
  { value: 'scripts', label: 'Scripts' },
  { value: 'docs', label: 'Docs' },
];

export default function App() {
  const dispatch = useAppDispatch();
  const error = useAppSelector((s) => (s.portal.status === 'error' ? s.portal.error : undefined));
  const [tab, setTab] = useState('scripts');

  useEffect(() => {
    dispatch(fetchScripts());
    dispatch(fetchWorkflows());
  }, [dispatch]);

  return (
    <div className="flex flex-col min-h-screen overflow-x-hidden">
      <header className="flex items-center gap-3 px-4 py-2 border-b">
        <h1 className="text-lg font-semibold">Socrata Toolbox</h1>
        <span className="text-xs text-muted-foreground">local only · 127.0.0.1</span>
        <div className="ml-auto flex items-center gap-4">
          <ContextBar />
          <SessionPanel />
          <Tabs value={tab} onValueChange={setTab} items={TABS} />
        </div>
      </header>
      {error && <Alert variant="error">{error}</Alert>}
      {tab === 'docs' ? (
        <main className="p-4"><DocsList /></main>
      ) : (
        <div className="grid grid-cols-[320px_minmax(0,1fr)] flex-1 min-h-0">
          <nav className="border-r p-3 overflow-y-auto overflow-x-hidden max-h-[calc(100vh-49px)]"><ScriptList /></nav>
          <main className="p-4 flex flex-col gap-4 min-w-0">
            <ScriptDetail />
          </main>
        </div>
      )}
    </div>
  );
}
