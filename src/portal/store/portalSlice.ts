import { createAsyncThunk, createSelector, createSlice, type PayloadAction } from '@reduxjs/toolkit';
import { api } from '../api';
import type { RunResult, ScriptDetail, ScriptSummary, Workflow } from '../types';

interface RunState {
  status: 'idle' | 'running' | 'done' | 'error';
  result?: RunResult;
  error?: string;
}

export interface ContextState {
  domain: string;
  fourByFour: string;
}

export type RiskFilter = 'all' | 'read' | 'write' | 'destructive';

interface PortalState {
  riskFilter: RiskFilter;
  activeStep: { workflowId: string; index: number } | null;
  context: ContextState;
  items: ScriptSummary[];
  workflows: Workflow[];
  status: 'idle' | 'loading' | 'ready' | 'error';
  error?: string;
  filter: string;
  selectedId: string | null;
  detail: ScriptDetail | null;
  run: RunState;
}

const initialState: PortalState = {
  riskFilter: 'all',
  activeStep: null,
  context: { domain: '', fourByFour: '' },
  items: [],
  workflows: [],
  status: 'idle',
  filter: '',
  selectedId: null,
  detail: null,
  run: { status: 'idle' },
};

export const fetchScripts = createAsyncThunk('portal/fetchScripts', () => api.listScripts());
export const fetchWorkflows = createAsyncThunk('portal/fetchWorkflows', () => api.listWorkflows());
export const selectScript = createAsyncThunk('portal/selectScript', (id: string) => api.getScript(id));
export const runSelected = createAsyncThunk(
  'portal/runSelected',
  ({ args, confirm }: { args: string[]; confirm: boolean }, { getState }) => {
    const { portal } = getState() as { portal: PortalState };
    if (!portal.selectedId) throw new Error('No script selected');
    return api.runScript(portal.selectedId, args, confirm);
  },
);

const slice = createSlice({
  name: 'portal',
  initialState,
  reducers: {
    setFilter(state, action: PayloadAction<string>) {
      state.filter = action.payload;
    },
    setActiveStep(state, action: PayloadAction<PortalState['activeStep']>) {
      state.activeStep = action.payload;
    },
    setRiskFilter(state, action: PayloadAction<RiskFilter>) {
      state.riskFilter = action.payload;
    },
    setContext(state, action: PayloadAction<Partial<ContextState>>) {
      state.context = { ...state.context, ...action.payload };
    },
  },
  extraReducers: (b) => {
    b.addCase(fetchScripts.pending, (s) => {
      s.status = 'loading';
    })
      .addCase(fetchScripts.fulfilled, (s, a) => {
        s.status = 'ready';
        s.items = a.payload;
      })
      .addCase(fetchScripts.rejected, (s, a) => {
        s.status = 'error';
        s.error = a.error.message;
      })
      .addCase(fetchWorkflows.fulfilled, (s, a) => {
        s.workflows = a.payload;
      })
      .addCase(selectScript.pending, (s, a) => {
        s.selectedId = a.meta.arg;
        s.run = { status: 'idle' };
      })
      .addCase(selectScript.fulfilled, (s, a) => {
        s.detail = a.payload;
        s.run = { status: 'idle' };
      })
      .addCase(runSelected.pending, (s) => {
        s.run = { status: 'running' };
      })
      .addCase(runSelected.fulfilled, (s, a) => {
        s.run = { status: 'done', result: a.payload };
      })
      .addCase(runSelected.rejected, (s, a) => {
        s.run = { status: 'error', error: a.error.message };
      });
  },
});

export const { setFilter, setContext, setActiveStep, setRiskFilter } = slice.actions;
export default slice.reducer;

type Root = { portal: PortalState };
export const selectFilteredScripts = createSelector(
  [(state: Root) => state.portal.items, (state: Root) => state.portal.filter, (state: Root) => state.portal.riskFilter],
  (items, filter, risk) => {
    const q = filter.toLowerCase();
    return items.filter(
      (i) =>
        (risk === 'all' || i.risk === risk) &&
        [i.id, i.title, i.summary, i.category, i.subcategory, i.method, i.url].join(' ').toLowerCase().includes(q),
    );
  },
);

export const selectFilteredWorkflows = createSelector(
  [(state: Root) => state.portal.workflows, (state: Root) => state.portal.filter],
  (workflows, filter) => {
    const q = filter.toLowerCase();
    return workflows.filter((w) => `${w.name} ${w.description}`.toLowerCase().includes(q));
  },
);
