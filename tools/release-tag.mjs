// Tag each merge to main with a release tag. The tag's message is the public release note in Credits.
// Run by .github/workflows/release-tag.yml on every push to main. Run: node tools/release-tag.mjs
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

export const TAG = /^v(\d{4}\.\d{2}\.\d{2})(?:\.(\d+))?$/;
const ZONE = 'America/New_York';

// The release day in New York, as YYYY.MM.DD.
export function releaseDay(date) {
  const part = Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: ZONE, year: 'numeric', month: '2-digit',
    day: '2-digit' }).formatToParts(date).map(p => [p.type, p.value]));
  return `${part.year}.${part.month}.${part.day}`;
}

// The first tag of a day has no suffix. The second is .2, then .3.
export function nextTag(day, tags) {
  let last = 0;
  for (const t of tags) {
    const m = TAG.exec(t);
    if (m && m[1] === day) last = Math.max(last, m[2] ? Number(m[2]) : 1);
  }
  return last ? `v${day}.${last + 1}` : `v${day}`;
}

// A "Release note:" line in the PR body wins. Otherwise the PR title, without a Conventional Commits prefix.
export function releaseNote({ number, title, body }) {
  const line = /^\s*release note:\s*(.+?)\s*$/im.exec(body || '');
  let note = line ? line[1] : title.replace(/^\w+(\([^)]*\))?!?:\s*/, '').trim();
  note = note.charAt(0).toUpperCase() + note.slice(1);
  return number ? `${note} (PR #${number})` : note;
}

// What Changed lists the notes of changes.txt, then one for each release after this one.
const LAST_IN_CHANGES = 'v2026.12.18.10';

// "<tag> <note>" lines, newest first, to the notes What Changed adds: oldest first, with no tag or PR numbers.
export function viewerNotes(releases) {
  const end = releases.findIndex(line => line.split(' ')[0] === LAST_IN_CHANGES);
  return releases.slice(0, Math.max(end, 0)).reverse()
    .map(line => line.slice(line.indexOf(' ') + 1).replace(/\s*\((?:PRs? )?#\d[^)]*\)/g, ''));
}

const git = (...args) => execFileSync('git', args, { encoding: 'utf8' }).trim();

async function mergedPull(repo, sha, token) {
  const res = await fetch(`https://api.github.com/repos/${repo}/commits/${sha}/pulls`, {
    headers: { accept: 'application/vnd.github+json', authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error(`GitHub API ${res.status} for ${sha}`);
  return (await res.json()).find(p => p.merged_at && p.base.ref === 'main');
}

async function main() {
  const { GITHUB_REPOSITORY: repo, GITHUB_SHA: sha, GITHUB_TOKEN: token } = process.env;
  if (!repo || !sha || !token) throw new Error('needs GITHUB_REPOSITORY, GITHUB_SHA and GITHUB_TOKEN');
  const pull = await mergedPull(repo, sha, token);
  const note = releaseNote(pull ? { number: pull.number, title: pull.title, body: pull.body }
    : { title: git('log', '-1', '--format=%s', sha) });
  for (let attempt = 1; ; attempt++) {
    git('fetch', '--force', '--tags', 'origin');
    const own = git('tag', '--points-at', sha).split('\n').find(t => TAG.test(t));
    if (own) return console.log(`${sha} already has ${own}`);
    const tag = nextTag(releaseDay(new Date()), git('tag', '--list', 'v20*').split('\n'));
    git('tag', '-a', tag, sha, '-m', note);
    try {
      git('push', 'origin', `refs/tags/${tag}`);
      return console.log(`${tag} ${note}`);
    } catch (err) {
      git('tag', '-d', tag);
      if (attempt === 5) throw err;
    }
  }
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) await main();
