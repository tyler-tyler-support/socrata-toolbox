import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import portal from './store/portalSlice';
import session from './store/sessionSlice';
import App from './App';
import { api } from './api';

jest.mock('./api');
const mocked = api as jest.Mocked<typeof api>;

const script = (id: string, extra = {}) => ({
  id,
  name: id.split('/').pop()!,
  area: id.split('/').slice(0, -1).join('/'),
  category: 'Cat A',
  subcategory: 'Sub A',
  workflows: [] as string[],
  summary: `summary of ${id}`,
  language: 'python',
  destructive: false,
  ...extra,
});
const none = { SOCRATA_COOKIE: false, SOCRATA_CSRF: false, API_KEY: false, API_SECRET: false };

function setup() {
  const store = configureStore({ reducer: { portal, session } });
  render(
    <Provider store={store}>
      <App />
    </Provider>,
  );
}

beforeEach(() => {
  jest.resetAllMocks();
  mocked.listScripts.mockResolvedValue([
    script('requests/configs/get-configs.py', { workflows: ['wf1'] }),
    script('requests/roles/remove-users.py', { destructive: true, category: 'Cat B', subcategory: 'Sub B', workflows: ['wf1'] }),
  ]);
  mocked.listWorkflows.mockResolvedValue([
    {
      id: 'wf1',
      name: 'Cleanup flow',
      description: 'Look up, then clean.',
      categories: ['Cat A', 'Cat B'],
      steps: [
        { id: 'requests/configs/get-configs.py', label: '1. Look up' },
        { id: 'requests/roles/remove-users.py', label: '2. Remove' },
      ],
    },
  ]);
  mocked.getScript.mockImplementation(async (id) => ({ ...script(id, { destructive: id.includes('remove') }), doc: `DOC for ${id}` }));
  mocked.getSession.mockResolvedValue(none);
  mocked.listDocs.mockResolvedValue([{ name: 'guide.md' }]);
  mocked.runScript.mockResolvedValue({ exit_code: 0, stdout: 'hello out', stderr: '', timed_out: false });
});

describe('portal App', () => {
  it('lists scripts grouped by area with a destructive badge, and filters', async () => {
    setup();
    expect(await screen.findByText('get-configs.py')).toBeInTheDocument();
    expect(screen.getByText('destructive')).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Filter scripts'), 'remove');
    expect(screen.queryByText('get-configs.py')).not.toBeInTheDocument();
    expect(screen.getByText('remove-users.py')).toBeInTheDocument();
  });

  it('groups scripts by category then subcategory', async () => {
    setup();
    await screen.findByText('get-configs.py');
    for (const t of ['Cat A', 'Sub A', 'Cat B', 'Sub B', 'Workflows']) expect(screen.getByText(t)).toBeInTheDocument();
  });

  it('lists workflows with ordered steps that are also listed under their categories', async () => {
    setup();
    await userEvent.click(await screen.findByText(/Cleanup flow/));
    expect(screen.getByText('Look up, then clean.')).toBeInTheDocument();
    expect(screen.getByText('1. Look up')).toBeInTheDocument();
    expect(screen.getByText('2. Remove')).toBeInTheDocument();
    expect(screen.getAllByText('get-configs.py')).toHaveLength(2);
    await userEvent.click(screen.getByRole('button', { name: /1\. Look up/ }));
    expect(await screen.findByText('DOC for requests/configs/get-configs.py')).toBeInTheDocument();
  });

  it('keeps credentials in the header, not the page body', async () => {
    setup();
    const header = await screen.findByRole('banner');
    expect(within(header).getByRole('button', { name: /Credentials/ })).toHaveTextContent('0/4');
    expect(screen.queryByLabelText('API_KEY')).not.toBeInTheDocument();
  });

  it('nests collapsible levels: section > workflow, category > subcategory', async () => {
    setup();
    await screen.findByText('get-configs.py');
    // subcategory collapses on its own, leaving the category header and sibling categories
    await userEvent.click(screen.getByRole('button', { name: /Sub A/ }));
    expect(screen.queryByText('get-configs.py')).not.toBeInTheDocument();
    expect(screen.getByText('remove-users.py')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Sub A/ }));
    expect(screen.getByText('get-configs.py')).toBeInTheDocument();
    // category collapses everything under it
    await userEvent.click(screen.getByRole('button', { name: /Cat B/ }));
    expect(screen.queryByText('remove-users.py')).not.toBeInTheDocument();
    // workflows section collapses its workflows
    await userEvent.click(screen.getByRole('button', { name: /^Workflows/ }));
    expect(screen.queryByText(/Cleanup flow/)).not.toBeInTheDocument();
  });

  it('imports the login from the browser by domain and shows only status', async () => {
    mocked.importBrowserSession.mockResolvedValue({ ...none, SOCRATA_COOKIE: true, SOCRATA_CSRF: true });
    setup();
    await userEvent.click(await screen.findByRole('button', { name: /Credentials/ }));
    await userEvent.type(screen.getByLabelText('Browser domain'), 'data.example.gov');
    await userEvent.selectOptions(screen.getByLabelText('Browser'), 'firefox');
    await userEvent.click(screen.getByRole('button', { name: 'Import from browser' }));
    await waitFor(() => expect(mocked.importBrowserSession).toHaveBeenCalledWith('data.example.gov', 'firefox'));
    expect(screen.getByRole('button', { name: /Credentials/ })).toHaveTextContent('2/4');
  });

  it('shows why a browser import failed', async () => {
    mocked.importBrowserSession.mockRejectedValue(new Error('No _frontend_session cookie'));
    setup();
    await userEvent.click(await screen.findByRole('button', { name: /Credentials/ }));
    await userEvent.type(screen.getByLabelText('Browser domain'), 'data.example.gov');
    await userEvent.click(screen.getByRole('button', { name: 'Import from browser' }));
    expect(await screen.findByText(/No _frontend_session cookie/)).toBeInTheDocument();
  });

  it('shows the docstring when a script is selected and prefills --dry-run for destructive scripts', async () => {
    setup();
    await userEvent.click(await screen.findByText('remove-users.py'));
    expect(await screen.findByText('DOC for requests/roles/remove-users.py')).toBeInTheDocument();
    expect(screen.getByLabelText('Arguments')).toHaveValue('--dry-run ');
  });

  it('runs a safe script and shows output', async () => {
    setup();
    await userEvent.click(await screen.findByText('get-configs.py'));
    await screen.findByText(/DOC for/);
    await userEvent.type(screen.getByLabelText('Arguments'), '--domain "a b"');
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    expect(await screen.findByText('hello out')).toBeInTheDocument();
    expect(mocked.runScript).toHaveBeenCalledWith('requests/configs/get-configs.py', ['--domain', 'a b'], false);
    expect(screen.getByText('exit 0')).toBeInTheDocument();
  });

  it('requires confirmation before a destructive run without --dry-run', async () => {
    setup();
    await userEvent.click(await screen.findByText('remove-users.py'));
    const args = await screen.findByLabelText('Arguments');
    await userEvent.clear(args);
    await userEvent.type(args, '--execute');
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    expect(mocked.runScript).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(mocked.runScript).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    await userEvent.click(screen.getByRole('button', { name: 'Run anyway' }));
    await waitFor(() => expect(mocked.runScript).toHaveBeenCalledWith('requests/roles/remove-users.py', ['--execute'], true));
  });

  it('runs a destructive script with --dry-run without a prompt', async () => {
    setup();
    await userEvent.click(await screen.findByText('remove-users.py'));
    await screen.findByText(/DOC for/);
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    await waitFor(() => expect(mocked.runScript).toHaveBeenCalledWith('requests/roles/remove-users.py', ['--dry-run'], false));
  });

  it('shows a run error', async () => {
    mocked.runScript.mockRejectedValue(new Error('boom'));
    setup();
    await userEvent.click(await screen.findByText('get-configs.py'));
    await screen.findByText(/DOC for/);
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    expect(await screen.findByText('boom')).toBeInTheDocument();
  });

  it('saves session credentials, clears the inputs and reports which are set', async () => {
    mocked.saveSession.mockResolvedValue({ ...none, API_KEY: true });
    setup();
    await userEvent.click(await screen.findByRole('button', { name: /Credentials/ }));
    const key = await screen.findByLabelText('API_KEY');
    await userEvent.type(key, 'secret-value');
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(mocked.saveSession).toHaveBeenCalledWith({ API_KEY: 'secret-value' }));
    await waitFor(() => expect(key).toHaveValue(''));
    expect(screen.getByRole('button', { name: /Credentials/ })).toHaveTextContent('1/4');
  });

  it('lists docs on the Docs tab', async () => {
    setup();
    await userEvent.click(await screen.findByRole('tab', { name: 'Docs' }));
    const link = await screen.findByRole('link', { name: 'guide.md' });
    expect(link).toHaveAttribute('href', '/docs/guide.md');
    expect(within(link.parentElement!).getByRole('link')).toBe(link);
  });

  it('shows a load error', async () => {
    mocked.listScripts.mockRejectedValue(new Error('server down'));
    setup();
    expect(await screen.findByText('server down')).toBeInTheDocument();
  });
});
