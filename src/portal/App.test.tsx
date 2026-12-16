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
  risk: 'read' as 'read' | 'write' | 'destructive',
  supports_dry_run: true,
  no_confirm_flag: false,
  interactive: false,
  has_cli: true,
  ...extra,
});
const none = { SOCRATA_COOKIE: false, SOCRATA_CSRF: false, API_KEY: false, API_SECRET: false };

const only = (item: ReturnType<typeof script>) => {
  mocked.listScripts.mockResolvedValue([item]);
  mocked.getScript.mockResolvedValue({ ...item, doc: `DOC for ${item.id}` });
};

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
    script('requests/roles/remove-users.py', { destructive: true, risk: 'destructive', category: 'Cat B', subcategory: 'Sub B', workflows: ['wf1'] }),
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
  mocked.getScript.mockImplementation(async (id) => ({ ...script(id, id.includes('remove') ? { destructive: true, risk: 'destructive' } : {}), doc: `DOC for ${id}` }));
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

  it('shows the docstring when a script is selected and defaults risky scripts to Preview', async () => {
    setup();
    await userEvent.click(await screen.findByText('remove-users.py'));
    expect(await screen.findByText('DOC for requests/roles/remove-users.py')).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Preview' })).toHaveAttribute('aria-selected', 'true');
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
    await userEvent.type(args, '--execute');
    await userEvent.click(screen.getByRole('tab', { name: 'Execute' }));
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

  it('badges writes separately from destructive and requires confirmation for them', async () => {
    only(script('requests/p/publish_it.py', { risk: 'write', supports_dry_run: false }));
    setup();
    expect(await screen.findByText('writes')).toBeInTheDocument();
    await userEvent.click(screen.getByText('publish_it.py'));
    await screen.findByText(/DOC for/);
    expect(screen.getByLabelText('Arguments')).toHaveValue('');
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    expect(mocked.runScript).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Run anyway' }));
    await waitFor(() => expect(mocked.runScript).toHaveBeenCalledWith('requests/p/publish_it.py', [], true));
  });

  it('blocks non-dry runs of scripts that need a terminal', async () => {
    only(script('requests/p/remove_x.py', { destructive: true, risk: 'destructive', interactive: true }));
    setup();
    await userEvent.click(await screen.findByText('remove_x.py'));
    expect(await screen.findByText(/needs a terminal/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Run' })).toBeEnabled();
    await userEvent.click(screen.getByRole('tab', { name: 'Execute' }));
    expect(screen.getByRole('button', { name: 'Run' })).toBeDisabled();
  });

  it('explains scripts configured in source instead of by arguments', async () => {
    only(script('requests/p/baked.py', { has_cli: false }));
    setup();
    await userEvent.click(await screen.findByText('baked.py'));
    expect(await screen.findByText(/no command-line arguments/i)).toBeInTheDocument();
  });

  it('puts legacy and helper scripts in collapsed sections with titles, pointing legacy at its replacement', async () => {
    mocked.listScripts.mockResolvedValue([
      script('requests/a/new.py', { title: 'Shiny new' }),
      script('requests/a/old-cookie-auth.py', { status: 'legacy', replaced_by: 'requests/a/new.py', title: 'Old twin' }),
      script('requests/a/helper.py', { status: 'helper', title: 'Auth helper' }),
    ]);
    mocked.getScript.mockImplementation(async (id) => ({ ...script(id, id.includes('old') ? { status: 'legacy', replaced_by: 'requests/a/new.py' } : {}), doc: `DOC ${id}` }));
    setup();
    expect(await screen.findByText('Shiny new')).toBeInTheDocument();
    expect(screen.queryByText('Old twin')).not.toBeInTheDocument();
    expect(screen.queryByText('Auth helper')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /^Legacy/ }));
    await userEvent.click(await screen.findByText('Old twin'));
    expect(await screen.findByText(/Superseded by/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Open replacement' }));
    expect(await screen.findByText('DOC requests/a/new.py')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /^Helpers/ }));
    expect(await screen.findByText('Auth helper')).toBeInTheDocument();
  });

  const endpoint = (id: string, extra = {}) =>
    script(id, { language: 'endpoint', name: 'Delete Asset', title: 'Delete Asset', category: 'Admin', subcategory: 'API endpoints', params: ['4x4'], flags: [], ...extra });

  it('builds an endpoint form from its params, prefilled from the shared context', async () => {
    only(endpoint('endpoint:read-thing'));
    setup();
    await userEvent.type(await screen.findByLabelText('Context domain'), 'data.example.gov');
    await userEvent.type(screen.getByLabelText('Context 4x4'), 'abcd-1234');
    await userEvent.click(await screen.findByText('Delete Asset'));
    await screen.findByText(/DOC for/);
    expect(screen.getByLabelText('4x4')).toHaveValue('abcd-1234');
    expect(screen.queryByLabelText('Arguments')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    await waitFor(() =>
      expect(mocked.runScript).toHaveBeenCalledWith('endpoint:read-thing', ['--domain', 'data.example.gov', '--param', '4x4=abcd-1234'], false),
    );
  });

  it('disables an endpoint run until domain and params are filled', async () => {
    only(endpoint('endpoint:read-thing'));
    setup();
    await userEvent.click(await screen.findByText('Delete Asset'));
    await screen.findByText(/DOC for/);
    expect(screen.getByRole('button', { name: 'Run' })).toBeDisabled();
    expect(screen.getByText(/Set the domain/)).toBeInTheDocument();
  });

  it('previews a write endpoint by default and confirms before executing for real', async () => {
    only(endpoint('endpoint:del', { risk: 'destructive', destructive: true }));
    setup();
    await userEvent.type(await screen.findByLabelText('Context domain'), 'd.gov');
    await userEvent.type(screen.getByLabelText('Context 4x4'), 'abcd-1234');
    await userEvent.click(await screen.findByText('Delete Asset'));
    await screen.findByText(/DOC for/);
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    await waitFor(() => expect(mocked.runScript).toHaveBeenLastCalledWith('endpoint:del', ['--domain', 'd.gov', '--param', '4x4=abcd-1234', '--dry-run'], false));
    await userEvent.click(screen.getByRole('tab', { name: 'Execute' }));
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    await userEvent.click(screen.getByRole('button', { name: 'Run anyway' }));
    await waitFor(() => expect(mocked.runScript).toHaveBeenLastCalledWith('endpoint:del', ['--domain', 'd.gov', '--param', '4x4=abcd-1234'], true));
  });

  it('fills --domain from the context for scripts that accept it', async () => {
    only(script('requests/p/get_x.py', { flags: ['--domain'] }));
    setup();
    await userEvent.type(await screen.findByLabelText('Context domain'), 'd.gov');
    await userEvent.click(await screen.findByText('get_x.py'));
    await screen.findByText(/DOC for/);
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    await waitFor(() => expect(mocked.runScript).toHaveBeenCalledWith('requests/p/get_x.py', ['--domain', 'd.gov'], false));
  });

  it('warns when an item needs credentials that are not set', async () => {
    only(script('requests/p/needs_key.py', { auth: ['API_KEY', 'API_SECRET'] }));
    setup();
    await userEvent.click(await screen.findByText('needs_key.py'));
    expect(await screen.findByText(/Needs credentials \(API_KEY or API_SECRET\)/)).toBeInTheDocument();
  });

  it('shows HTTP status and copies output / curl for endpoint results', async () => {
    const writeText = jest.fn();
    Object.assign(navigator, { clipboard: { writeText } });
    only(endpoint('endpoint:read-thing', { params: [] }));
    mocked.runScript.mockResolvedValue({ exit_code: 0, stdout: 'GET https://d.gov/api/health -> 200\n{"ok": true}', stderr: '', timed_out: false });
    setup();
    await userEvent.type(await screen.findByLabelText('Context domain'), 'd.gov');
    await userEvent.click(await screen.findByText('Delete Asset'));
    await screen.findByText(/DOC for/);
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    expect(await screen.findByText('HTTP 200')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Copy as curl' }));
    expect(writeText).toHaveBeenLastCalledWith(`curl -X GET 'https://d.gov/api/health' -H "Cookie: $SOCRATA_COOKIE" -H "X-CSRF-Token: $SOCRATA_CSRF"`);
    await userEvent.click(screen.getByRole('button', { name: 'Copy output' }));
    expect(writeText).toHaveBeenLastCalledWith('GET https://d.gov/api/health -> 200\n{"ok": true}');
  });

  it('labels a dry run as a preview', async () => {
    only(endpoint('endpoint:del', { risk: 'destructive', destructive: true, params: [] }));
    mocked.runScript.mockResolvedValue({ exit_code: 0, stdout: 'DRY RUN: DELETE https://d.gov/api/views/x', stderr: '', timed_out: false });
    setup();
    await userEvent.type(await screen.findByLabelText('Context domain'), 'd.gov');
    await userEvent.click(await screen.findByText('Delete Asset'));
    await screen.findByText(/DOC for/);
    await userEvent.click(screen.getByRole('button', { name: 'Run' }));
    expect(await screen.findByText('Preview', { selector: 'forge-badge' })).toBeInTheDocument();
  });

  it('lists troubleshoot workflows in their own section and steps through them', async () => {
    mocked.listWorkflows.mockResolvedValue([
      { id: 't1', kind: 'troubleshoot', name: 'Not updating', description: 'Walk it.', categories: ['Cat A'], steps: [
        { id: 'requests/configs/get-configs.py', label: '1. First' },
        { id: 'requests/roles/remove-users.py', label: '2. Second' },
      ] },
    ]);
    setup();
    await userEvent.click(await screen.findByText(/Not updating/));
    expect(screen.getByRole('button', { name: /^Troubleshoot/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^Workflows/ })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /1\. First/ }));
    expect(await screen.findByText(/Not updating: step 1 of 2/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Back' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByText(/step 2 of 2/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    // picking a script from the category tree leaves the workflow
    const tree = screen.getAllByText('get-configs.py');
    await userEvent.click(tree[tree.length - 1]);
    await waitFor(() => expect(screen.queryByText(/step \d of 2/)).not.toBeInTheDocument());
  });

  it('searches endpoint URL and method, and filters by risk chips', async () => {
    mocked.listScripts.mockResolvedValue([
      script('endpoint:a', { title: 'Alpha', name: 'Alpha', method: 'GET', url: 'https://{domain}/api/views/{4x4}' }),
      script('endpoint:b', { title: 'Bravo', name: 'Bravo', method: 'DELETE', url: 'https://{domain}/api/roles', risk: 'destructive', destructive: true }),
      script('endpoint:c', { title: 'Charlie', name: 'Charlie', method: 'POST', url: 'https://{domain}/api/x', risk: 'write' }),
    ]);
    setup();
    await screen.findByText('Alpha');
    await userEvent.type(screen.getByLabelText('Filter scripts'), 'api/roles');
    expect(screen.queryByText('Alpha')).not.toBeInTheDocument();
    expect(screen.getByText('Bravo')).toBeInTheDocument();
    await userEvent.clear(screen.getByLabelText('Filter scripts'));
    await userEvent.type(screen.getByLabelText('Filter scripts'), 'post');
    expect(screen.getByText('Charlie')).toBeInTheDocument();
    expect(screen.queryByText('Bravo')).not.toBeInTheDocument();
    await userEvent.clear(screen.getByLabelText('Filter scripts'));
    await userEvent.click(screen.getByRole('button', { name: 'Destructive' }));
    expect(screen.getByText('Bravo')).toBeInTheDocument();
    expect(screen.queryByText('Alpha')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'All' }));
    expect(screen.getByText('Alpha')).toBeInTheDocument();
  });

  it('shows linked reference docs and the folder README on the detail view', async () => {
    only(script('requests/p/get_x.py', { docs: ['Gateway Plugin and Schedule API Reference.md'] }));
    mocked.getScript.mockResolvedValue({ ...script('requests/p/get_x.py', { docs: ['Gateway Plugin and Schedule API Reference.md'] }), doc: 'DOC x', readme: '# Folder notes' });
    setup();
    await userEvent.click(await screen.findByText('get_x.py'));
    const link = await screen.findByRole('link', { name: 'Gateway Plugin and Schedule API Reference.md' });
    expect(link).toHaveAttribute('href', '/docs/Gateway%20Plugin%20and%20Schedule%20API%20Reference.md');
    expect(screen.queryByText('# Folder notes')).not.toBeInTheDocument();
    await userEvent.click(screen.getByText('Folder README'));
    expect(await screen.findByText('# Folder notes')).toBeInTheDocument();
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
