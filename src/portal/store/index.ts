import { configureStore } from '@reduxjs/toolkit';
import portal from './portalSlice';
import session from './sessionSlice';

export const store = configureStore({ reducer: { portal, session } });
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
