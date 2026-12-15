import React from 'react';
import { createRoot } from 'react-dom/client';
import { Provider } from 'react-redux';
import { store } from './store';
import App from './App';
import '@tylertech/forge/dist/forge-core.css';
import '@tylertech/forge/dist/forge-tokens.css';
import '@tylertech/forge/dist/forge.css';
import '@popup/forge';
import '@popup/globals.css';
import './portal.css';

const container = document.getElementById('root');
if (container) {
  createRoot(container).render(
    <React.StrictMode>
      <Provider store={store}>
        <App />
      </Provider>
    </React.StrictMode>,
  );
}
