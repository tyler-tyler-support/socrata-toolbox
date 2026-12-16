import { configureStore } from '@reduxjs/toolkit';
import reducer, { fetchScripts, selectScript, runSelected, setFilter, selectFilteredScripts } from './portalSlice';
import { api } from '../api';

jest.mock('../api');
const mocked = api as jest.Mocked<typeof api>;

const make = () => configureStore({ reducer: { portal: reducer } });
const s = (id: string, extra = {}) => ({ id, name: id, area: 'a', category: 'c', subcategory: 's', workflows: [] as string[], summary: `sum ${id}`, language: 'python', destructive: false, risk: 'read' as const, supports_dry_run: true, no_confirm_flag: false, interactive: false, has_cli: true, ...extra });

describe('portalSlice', () => {
  beforeEach(() => jest.resetAllMocks());

  it('loads scripts', async () => {
    mocked.listScripts.mockResolvedValue([s('x.py')]);
    const store = make();
    await store.dispatch(fetchScripts());
    expect(store.getState().portal.items).toHaveLength(1);
    expect(store.getState().portal.status).toBe('ready');
  });

  it('records a load error', async () => {
    mocked.listScripts.mockRejectedValue(new Error('down'));
    const store = make();
    await store.dispatch(fetchScripts());
    expect(store.getState().portal.error).toBe('down');
  });

  it('filters by id and summary', async () => {
    mocked.listScripts.mockResolvedValue([s('x.py'), s('y.py', { summary: 'special' })]);
    const store = make();
    await store.dispatch(fetchScripts());
    store.dispatch(setFilter('spec'));
    expect(selectFilteredScripts(store.getState()).map((i) => i.id)).toEqual(['y.py']);
  });

  it('selecting loads detail and resets the run', async () => {
    mocked.getScript.mockResolvedValue({ ...s('x.py'), doc: 'DOC' });
    const store = make();
    await store.dispatch(selectScript('x.py'));
    expect(store.getState().portal.detail?.doc).toBe('DOC');
    expect(store.getState().portal.run.status).toBe('idle');
  });

  it('runs the selected script and stores output', async () => {
    mocked.getScript.mockResolvedValue({ ...s('x.py'), doc: '' });
    mocked.runScript.mockResolvedValue({ exit_code: 0, stdout: 'hi', stderr: '', timed_out: false });
    const store = make();
    await store.dispatch(selectScript('x.py'));
    await store.dispatch(runSelected({ args: ['--dry-run'], confirm: false }));
    expect(mocked.runScript).toHaveBeenCalledWith('x.py', ['--dry-run'], false);
    expect(store.getState().portal.run).toMatchObject({ status: 'done', result: { stdout: 'hi' } });
  });

  it('stores run errors', async () => {
    mocked.getScript.mockResolvedValue({ ...s('x.py'), doc: '' });
    mocked.runScript.mockRejectedValue(new Error('destructive script'));
    const store = make();
    await store.dispatch(selectScript('x.py'));
    await store.dispatch(runSelected({ args: [], confirm: false }));
    expect(store.getState().portal.run).toMatchObject({ status: 'error', error: 'destructive script' });
  });
});
