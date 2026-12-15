#!/usr/bin/env node
// Keeps the shared UI library identical to the upstream copy in nacho-request-refactor.
//   node tools/ui-sync.js check   exit 1 if any synced file differs from upstream
//   node tools/ui-sync.js pull    overwrite local synced files with upstream
// Upstream path: $NACHO_DIR or ../nacho-request-refactor. Upstream is the source of truth:
// change the library there first, then pull here.
const fs = require('fs');
const path = require('path');

const upstream = path.resolve(process.env.NACHO_DIR || path.join(__dirname, '..', '..', 'nacho-request-refactor'));
const root = path.resolve(__dirname, '..');

// Directories synced recursively, plus individual files.
const DIRS = ['src/popup/components/ui'];
const FILES = [
  'src/popup/forge.ts',
  'src/popup/globals.css',
  'src/popup/utils/themeColors.ts',
  'src/popup/utils/themeColors.test.ts',
  'src/popup/utils/baseThemes.ts',
  'src/popup/utils/baseThemes.test.ts',
  'src/popup/utils/themeContrast.test.ts',
  'src/popup/__tests__/forge-theme.test.ts',
  'src/shared/utils/cn.ts',
  'src/lib/utils.ts',
  'postcss.config.js',
];

function list() {
  const out = [...FILES];
  for (const d of DIRS) {
    for (const f of fs.readdirSync(path.join(upstream, d))) out.push(`${d}/${f}`);
  }
  return out;
}

const mode = process.argv[2];
if (!['check', 'pull'].includes(mode)) { console.error('usage: ui-sync.js check|pull'); process.exit(2); }
if (!fs.existsSync(upstream)) { console.error(`upstream not found: ${upstream} (set NACHO_DIR)`); process.exit(2); }

const read = (p) => (fs.existsSync(p) ? fs.readFileSync(p) : null);
let drift = 0;
for (const rel of list()) {
  const up = read(path.join(upstream, rel));
  const local = read(path.join(root, rel));
  if (up && local && up.equals(local)) continue;
  drift += 1;
  if (mode === 'pull' && up) {
    fs.mkdirSync(path.dirname(path.join(root, rel)), { recursive: true });
    fs.writeFileSync(path.join(root, rel), up);
    console.log(`pulled  ${rel}`);
  } else {
    console.log(`${local ? 'differs' : 'missing'}  ${rel}`);
  }
}
if (mode === 'check') { console.log(drift ? `${drift} file(s) drifted from upstream` : 'in sync with upstream'); process.exit(drift ? 1 : 0); }
console.log(drift ? `${drift} file(s) updated` : 'already in sync');
