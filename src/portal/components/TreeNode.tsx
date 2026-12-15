import type { ReactNode } from 'react';
import { Button } from '@popup/components/ui/Button';

/**
 * Collapsible tree row that nests freely. The shared Disclosure can't nest: its
 * forge-expansion-panel force-syncs the first descendant open-icon. This one is plain
 * state plus a Button, so any depth works. Children mount only while open.
 */
export function TreeNode({ open, onToggle, header, children }: { open: boolean; onToggle: () => void; header: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-col">
      <Button size="sm" variant="ghost" className="script-item tree-node" aria-expanded={open} onClick={onToggle}>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden="true" style={{ transform: open ? 'rotate(90deg)' : undefined, flexShrink: 0, marginRight: 6 }}>
          <path d="M9 6l6 6-6 6" />
        </svg>
        <span className="script-item-label">{header}</span>
      </Button>
      {open && <div className="flex flex-col gap-0.5 pl-3">{children}</div>}
    </div>
  );
}
