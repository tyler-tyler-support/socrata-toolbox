import { useMemo, useState } from 'react';
import { Badge } from '@popup/components/ui/Badge';
import { Button } from '@popup/components/ui/Button';
import { TextField } from '@popup/components/ui/TextField';
import { useAppDispatch, useAppSelector } from '../hooks';
import { selectFilteredScripts, selectFilteredWorkflows, selectScript, setActiveStep, setFilter, setRiskFilter, type RiskFilter } from '../store/portalSlice';
import type { ScriptSummary } from '../types';
import { TreeNode } from './TreeNode';

const Heading = ({ children, count, level }: { children: string; count: number; level: 1 | 2 }) => (
  <span className={level === 1 ? 'text-sm font-semibold' : 'text-xs font-semibold text-muted-foreground'}>
    {children} <span className="font-normal text-muted-foreground">({count})</span>
  </span>
);

/** Two-level tree: category → subcategory → scripts, in first-seen (server) order. */
function groupByCategory(items: ScriptSummary[]) {
  const cats = new Map<string, Map<string, ScriptSummary[]>>();
  for (const item of items) {
    const subs = cats.get(item.category) ?? new Map<string, ScriptSummary[]>();
    subs.set(item.subcategory, [...(subs.get(item.subcategory) ?? []), item]);
    cats.set(item.category, subs);
  }
  return [...cats.entries()];
}

export function ScriptList() {
  const dispatch = useAppDispatch();
  const items = useAppSelector(selectFilteredScripts);
  const workflows = useAppSelector(selectFilteredWorkflows);
  const filter = useAppSelector((s) => s.portal.filter);
  const riskFilter = useAppSelector((s) => s.portal.riskFilter);
  const selectedId = useAppSelector((s) => s.portal.selectedId);
  const byId = useAppSelector((s) => s.portal.items);
  const [toggled, setToggled] = useState<Set<string>>(new Set());

  const active = useMemo(() => items.filter((i) => (i.status ?? 'active') === 'active'), [items]);
  const legacy = useMemo(() => items.filter((i) => i.status === 'legacy'), [items]);
  const helpers = useMemo(() => items.filter((i) => i.status === 'helper'), [items]);
  const tree = useMemo(() => groupByCategory(active), [active]);
  const nameOf = useMemo(() => new Map(byId.map((i) => [i.id, i])), [byId]);

  // Everything starts open except individual workflows.
  const closedByDefault = (key: string) => key.startsWith('wf:') || key.startsWith('arch:');
  const isOpen = (key: string) => filter !== '' || toggled.has(key) === closedByDefault(key);
  const toggle = (key: string) =>
    setToggled((prev) => {
      const next = new Set(prev);
      if (!next.delete(key)) next.add(key);
      return next;
    });

  const scriptButton = (id: string, name: string, label?: string, risk?: ScriptSummary['risk'], step?: { workflowId: string; index: number }) => (
    <Button key={id} size="sm" className="script-item" variant={id === selectedId ? 'secondary' : 'ghost'} onClick={() => {
      dispatch(setActiveStep(step ?? null));
      dispatch(selectScript(id));
    }}>
      <span className="script-item-label">
        {label && <span className="block text-[11px] text-muted-foreground">{label}</span>}
        {name}
      </span>
      {risk === 'destructive' && <Badge variant="destructive" className="ml-2">destructive</Badge>}
      {risk === 'write' && <Badge variant="secondary" className="ml-2">writes</Badge>}
    </Button>
  );

  return (
    <div className="flex flex-col gap-2">
      <TextField aria-label="Filter scripts" placeholder="Filter by name, URL, method, category…" value={filter} onChange={(e) => dispatch(setFilter(e.target.value))} />
      <div className="flex gap-0 text-xs" role="group" aria-label="Risk filter">
        {([['all', 'All'], ['read', 'Read'], ['write', 'Writes'], ['destructive', 'Destructive']] as [RiskFilter, string][]).map(([value, label]) => (
          <Button key={value} size="sm" className="px-1" variant={riskFilter === value ? 'secondary' : 'ghost'} aria-pressed={riskFilter === value} onClick={() => dispatch(setRiskFilter(value))}>
            {label}
          </Button>
        ))}
      </div>
      {[
        { key: 'sec:troubleshoot', label: 'Troubleshoot', list: workflows.filter((w) => w.kind === 'troubleshoot') },
        { key: 'sec:workflows', label: 'Workflows', list: workflows.filter((w) => w.kind !== 'troubleshoot') },
      ].map(({ key, label, list }) =>
        list.length > 0 ? (
          <TreeNode key={key} open={isOpen(key)} onToggle={() => toggle(key)} header={<Heading level={1} count={list.length}>{label}</Heading>}>
            {list.map((w) => (
              <TreeNode key={w.id} open={isOpen(`wf:${w.id}`)} onToggle={() => toggle(`wf:${w.id}`)} header={<Heading level={2} count={w.steps.length}>{w.name}</Heading>}>
                <p className="text-xs text-muted-foreground px-1 pb-1">{w.description}</p>
                {w.steps.map((st, index) => {
                  const s = nameOf.get(st.id);
                  return scriptButton(st.id, s?.title ?? s?.name ?? st.id, st.label, s?.risk, { workflowId: w.id, index });
                })}
              </TreeNode>
            ))}
          </TreeNode>
        ) : null,
      )}
      {tree.map(([category, subs]) => {
        const count = [...subs.values()].reduce((n, l) => n + l.length, 0);
        return (
          <TreeNode key={category} open={isOpen(`cat:${category}`)} onToggle={() => toggle(`cat:${category}`)} header={<Heading level={1} count={count}>{category}</Heading>}>
            {[...subs.entries()].map(([sub, scripts]) => (
              <TreeNode key={sub} open={isOpen(`sub:${category}/${sub}`)} onToggle={() => toggle(`sub:${category}/${sub}`)} header={<Heading level={2} count={scripts.length}>{sub || 'General'}</Heading>}>
                {scripts.map((s) => scriptButton(s.id, s.title ?? s.name, undefined, s.risk))}
              </TreeNode>
            ))}
          </TreeNode>
        );
      })}
      {[
        { key: 'arch:helpers', label: 'Helpers & examples', list: helpers },
        { key: 'arch:legacy', label: 'Legacy', list: legacy },
      ].map(({ key, label, list }) =>
        list.length > 0 ? (
          <TreeNode key={key} open={isOpen(key)} onToggle={() => toggle(key)} header={<Heading level={1} count={list.length}>{label}</Heading>}>
            {list.map((s) => scriptButton(s.id, s.title ?? s.name, undefined, s.risk))}
          </TreeNode>
        ) : null,
      )}
    </div>
  );
}
