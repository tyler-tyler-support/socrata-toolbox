import { parseArgs } from './parseArgs';

describe('parseArgs', () => {
  it('splits on whitespace', () => {
    expect(parseArgs('--dry-run --domain a.b')).toEqual(['--dry-run', '--domain', 'a.b']);
  });
  it('keeps quoted values together and strips quotes', () => {
    expect(parseArgs(`--name "My Config" --x 'a b'`)).toEqual(['--name', 'My Config', '--x', 'a b']);
  });
  it('returns [] for blank input', () => {
    expect(parseArgs('   ')).toEqual([]);
  });
});
