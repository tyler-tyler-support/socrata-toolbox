import { configureStore } from '@reduxjs/toolkit';
import reducer, { fetchSession, saveSession, clearSession } from './sessionSlice';
import { api } from '../api';

jest.mock('../api');
const mocked = api as jest.Mocked<typeof api>;
const none = { SOCRATA_COOKIE: false, SOCRATA_CSRF: false, API_KEY: false, API_SECRET: false };
const make = () => configureStore({ reducer: { session: reducer } });

describe('sessionSlice', () => {
  beforeEach(() => jest.resetAllMocks());

  it('loads which credentials are set', async () => {
    mocked.getSession.mockResolvedValue({ ...none, API_KEY: true });
    const store = make();
    await store.dispatch(fetchSession());
    expect(store.getState().session.state.API_KEY).toBe(true);
  });

  it('saves only non-empty values and never stores them client-side', async () => {
    mocked.saveSession.mockResolvedValue({ ...none, API_KEY: true });
    const store = make();
    await store.dispatch(saveSession({ API_KEY: 'k', API_SECRET: '' }));
    expect(mocked.saveSession).toHaveBeenCalledWith({ API_KEY: 'k' });
    expect(JSON.stringify(store.getState())).not.toContain('"k"');
  });

  it('clears', async () => {
    mocked.clearSession.mockResolvedValue(none);
    const store = make();
    await store.dispatch(clearSession());
    expect(store.getState().session.state).toEqual(none);
  });
});
