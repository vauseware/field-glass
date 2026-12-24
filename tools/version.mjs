// Stamp the shell and the poll response together. An identical upload needs no reload.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { viewerNotes } from './release-tag.mjs';

// Visitors' browsers keep a count of these notes, so the list only ever grows at the end.
const changes = readFileSync('changes.txt', 'utf8').split(/\r?\n/).map(s => s.trim()).filter(Boolean);

// Keep the bundled notes in source archives and shallow checkouts without ten release tags.
if (process.env.GIT_DIR || existsSync('.git')) {
  const releases = execFileSync('git', ['tag', '--merged', 'HEAD', '--sort=-version:refname',
    '--format=%(refname:short) %(subject)', 'v20*'], { encoding: 'utf8' }).trim().split('\n')
    .filter(line => /^v\d{4}\.\d{2}\.\d{2}(?:\.\d+)? .+/.test(line));
  if (releases.length >= 10) writeFileSync('dist/credits/releases.json', JSON.stringify(releases.slice(0, 10), null, 2) + '\n');
  changes.push(...viewerNotes(releases));
}

const hash = createHash('sha256').update(JSON.stringify(changes));
for (const file of readdirSync('dist', { recursive: true }).sort()) {
  const path = 'dist/' + file;
  if (statSync(path).isFile()) hash.update(file).update(readFileSync(path));
}
const build = hash.digest('hex').slice(0, 16);
const version = JSON.stringify({ build, changes }).replaceAll('<', '\\u003c');
const shell = readFileSync('dist/index.html', 'utf8');
writeFileSync('dist/index.html', shell.replace('<!-- build -->', () => `<script type="application/json" id="build">${version}</script>`));
writeFileSync('dist/version.json', version + '\n');
