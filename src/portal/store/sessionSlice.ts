import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { api } from '../api';
import type { SessionKey, SessionState } from '../types';

const empty: SessionState = { SOCRATA_COOKIE: false, SOCRATA_CSRF: false, API_KEY: false, API_SECRET: false };

export const fetchSession = createAsyncThunk('session/fetch', () => api.getSession());
export const saveSession = createAsyncThunk('session/save', (values: Partial<Record<SessionKey, string>>) => {
  const filled = Object.fromEntries(Object.entries(values).filter(([, v]) => v)) as Partial<Record<SessionKey, string>>;
  return api.saveSession(filled);
});
export const importBrowserSession = createAsyncThunk('session/importBrowser', ({ domain, browser }: { domain: string; browser: string }) =>
  api.importBrowserSession(domain, browser),
);
export const clearSession = createAsyncThunk('session/clear', () => api.clearSession());

const slice = createSlice({
  name: 'session',
  initialState: { state: empty },
  reducers: {},
  extraReducers: (b) => {
    for (const t of [fetchSession, saveSession, importBrowserSession, clearSession]) {
      b.addCase(t.fulfilled, (s, a) => {
        s.state = a.payload;
      });
    }
  },
});

export default slice.reducer;
