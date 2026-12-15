import { api } from './api';

const ok = (body: unknown) => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) } as Response);

describe('api', () => {
  beforeEach(() => {
    global.fetch = jest.fn();
  });

  it('lists scripts', async () => {
    (fetch as jest.Mock).mockReturnValue(ok([{ id: 'a.py' }]));
    expect(await api.listScripts()).toEqual([{ id: 'a.py' }]);
    expect(fetch).toHaveBeenCalledWith('/api/scripts', undefined);
  });

  it('posts a run with args and confirm', async () => {
    (fetch as jest.Mock).mockReturnValue(ok({ exit_code: 0, stdout: 'x', stderr: '', timed_out: false }));
    await api.runScript('a/b.py', ['--dry-run'], false);
    const [url, init] = (fetch as jest.Mock).mock.calls[0];
    expect(url).toBe('/api/run');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body)).toEqual({ id: 'a/b.py', args: ['--dry-run'], confirm: false });
  });

  it('throws the server error message on failure', async () => {
    (fetch as jest.Mock).mockReturnValue(
      Promise.resolve({ ok: false, status: 400, json: () => Promise.resolve({ error: 'nope' }) } as Response),
    );
    await expect(api.runScript('a.py', [], false)).rejects.toThrow('nope');
  });

  it('saves and clears session credentials', async () => {
    (fetch as jest.Mock).mockReturnValue(ok({ API_KEY: true, API_SECRET: false, SOCRATA_COOKIE: false, SOCRATA_CSRF: false }));
    await api.saveSession({ API_KEY: 'k' });
    expect(JSON.parse((fetch as jest.Mock).mock.calls[0][1].body)).toEqual({ API_KEY: 'k' });
    await api.clearSession();
    expect((fetch as jest.Mock).mock.calls[1][1].method).toBe('DELETE');
  });
});
