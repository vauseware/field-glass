// Stamp the shell and the poll response together. An identical upload needs no reload.
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';

const changes = readFileSync('changes.txt', 'utf8').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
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
