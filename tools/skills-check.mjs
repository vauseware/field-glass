// Checks the agent skills in .claude/skills/. No skill, workflow, AGENTS.md or CLAUDE.md may name a skill, plugin
// or agent from outside this repo (issue #346). Each skill is in the form both Claude Code and Codex load, and
// Codex's links in .agents/skills/ match the skills.
// Run: node tools/skills-check.mjs. npm run check runs it too.
import { readFileSync, readdirSync, lstatSync, readlinkSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const SKILLS = '.claude/skills', LINKS = '.agents/skills', WORKFLOWS = '.claude/workflows';

// Outside plugins the repo once leaned on, and the folder plugins install into. Any mention is a dependency.
const PLUGIN = /pstack|poteto|vstack|plugins\/cache/i;
// Their skills, playbooks and principles with names no other text would use.
const NAMED = /maintain-[a-z-]*verification-skill|prove-it-works|autopilot-stack|exhaust[- ]the[- ]design[- ]space|technical-writing|unslop/i;
const TITLED = /Prove It Works/;
// Their skills and playbooks with names that are also plain words. These count only when written as a name:
// in backticks, in bold or after a $.
const PLAIN = new Set(['how', 'architect', 'interrogate', 'arena', 'orchestrate', 'babysit']);
// A /name that is a folder at the root of the disk, not a command. A longer path never matches the rule at all.
const ROOTS = new Set(['tmp', 'dev', 'etc', 'usr', 'var', 'bin', 'opt', 'private', 'home']);
// The left of a URL such as about:blank, which is not a plugin's name.
const SCHEMES = new Set(['about', 'http', 'https', 'file', 'data', 'node', 'mailto']);

// The outside names one text uses. `own` holds the names a /name or $name may use: the repo's skills and workflows.
// `scripts` holds the npm script names, which have the plugin:skill form. Markdown gets every rule. Code gets only
// the lists of names, since a path or a regex there looks like /name.
// The lists cannot know every outside skill. The /name, $name and plugin:skill rules catch the ones they miss.
export function outside(text, { own, scripts = new Set(), markdown = true }) {
  const found = [];
  text.split('\n').forEach((line, i) => {
    const say = what => found.push(`line ${i + 1}: ${what}`);
    const plugin = line.match(PLUGIN) ?? line.match(NAMED) ?? line.match(TITLED);
    if (plugin) say(`names "${plugin[0]}", which is not in this repo`);
    if (!markdown) return;
    for (const m of line.matchAll(/(?<![\w.\/:-])[\/$]([a-z][a-z0-9-]*:[a-z][a-z0-9-]*)/g)) say(`names the plugin skill "${m[0]}"`);
    for (const m of line.matchAll(/(?<![\w.\/:<>~$-])\/([a-z][a-z0-9-]*)(?![\w\/-]|\.[\w\/]|:[a-z])/g))
      if (!own.has(m[1]) && !ROOTS.has(m[1])) say(`names the command "${m[0]}", which is not a skill in ${SKILLS}/ (end a path with a slash)`);
    for (const m of line.matchAll(/(?<![\w$])\$([a-z][a-z0-9-]*)(?![\w\/-])/g))
      if (!own.has(m[1]) && (m[1].includes('-') || PLAIN.has(m[1]))) say(`names the skill "${m[0]}", which is not in ${SKILLS}/`);
    for (const m of line.matchAll(/`([^`]+)`|\*\*([^*]+)\*\*/g)) {
      const name = m[1] ?? m[2];
      if (PLAIN.has(name.toLowerCase())) say(`names the outside skill "${name}"`);
      else if (/^[a-z][a-z0-9-]*:[a-z][a-z0-9-]*$/.test(name) && !scripts.has(name) && !SCHEMES.has(name.split(':')[0])) say(`names "${name}", which is no npm script, so it reads as a plugin skill`);
    }
  });
  return found;
}

// What is wrong with one SKILL.md as Claude Code and Codex read it. The rules are those of the skill validator Codex
// ships (quick_validate.py in its skill-creator): the frontmatter is YAML, with these keys only, a hyphenated name of
// 64 characters at most, and a description of 1024 at most with no < or >. Each value stays a plain one-line string.
const KEYS = new Set(['name', 'description', 'license', 'allowed-tools', 'metadata']);
export function format(text, folder) {
  const head = text.match(/^---\n([\s\S]*?)\n---\n/);
  if (!head) return ['no frontmatter: the file must open with --- name and description ---'];
  const found = [], field = {};
  for (const line of head[1].split('\n')) {
    const m = line.match(/^([a-z-]+): (.+)$/);
    if (!m) { found.push(`frontmatter line is not "key: value" on one line: ${line.slice(0, 60)}`); continue; }
    if (!KEYS.has(m[1])) found.push(`frontmatter key "${m[1]}" is not one Codex's validator allows (${[...KEYS].join(', ')})`);
    if (/: | #|:$|^[\[{&*!|>'"%@`]/.test(m[2])) found.push(`${m[1]} is not a plain YAML string: no ": ", no " #", no colon at the end, no opening quote or bracket`);
    field[m[1]] = m[2].trim();
  }
  const { name = '', description = '' } = field;
  if (name !== folder) found.push(`name "${name}" is not its folder's name "${folder}"`);
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(folder) || folder.length > 64) found.push('name must be lowercase letters, digits and single hyphens, 64 characters at most');
  if (!description) found.push('no description');
  if (description.length > 1024) found.push(`description is ${description.length} characters; the limit is 1024`);
  if (/[<>]/.test(description)) found.push("description has < or >, which Codex's validator refuses");
  return found;
}

function files(dir) {
  return readdirSync(join(ROOT, dir), { withFileTypes: true }).flatMap(e =>
    e.isDirectory() ? files(`${dir}/${e.name}`) : /\.(md|js|cjs|mjs|py|sh)$/.test(e.name) ? [`${dir}/${e.name}`] : []);
}

export function checkSkills() {
  const skills = readdirSync(join(ROOT, SKILLS), { withFileTypes: true }).filter(e => e.isDirectory()).map(e => e.name);
  const own = new Set([...skills, ...readdirSync(join(ROOT, WORKFLOWS)).map(f => f.replace(/\.js$/, ''))]);
  const scripts = new Set(Object.keys(JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8')).scripts));
  const problems = [];

  for (const path of [...files(SKILLS), ...files(WORKFLOWS), 'AGENTS.md', 'CLAUDE.md']) {
    const text = readFileSync(join(ROOT, path), 'utf8'), markdown = path.endsWith('.md');
    problems.push(...outside(text, { own, scripts, markdown }).map(p => `${path} ${p}`));
    // A path into .claude/ that a skill gives must exist. One followed by < or * is a pattern, not a path.
    if (markdown) for (const m of text.matchAll(/\.claude\/(?:skills|workflows)\/[\w.\/-]*[\w\/]/g))
      if (!/[<*]/.test(text[m.index + m[0].length] ?? '') && !existsSync(join(ROOT, m[0]))) problems.push(`${path} names ${m[0]}, which does not exist`);
  }

  for (const name of skills) {
    const path = `${SKILLS}/${name}/SKILL.md`;
    if (!existsSync(join(ROOT, path))) { problems.push(`${path} is missing`); continue; }
    problems.push(...format(readFileSync(join(ROOT, path), 'utf8'), name).map(p => `${path}: ${p}`));
    const link = join(ROOT, LINKS, name), target = `../../${SKILLS}/${name}`;
    const ok = lstatSync(link, { throwIfNoEntry: false })?.isSymbolicLink() && readlinkSync(link) === target;
    if (!ok) problems.push(`${LINKS}/${name} must be a link to ${target}, so Codex loads the skill: ln -s ${target} ${LINKS}/${name}`);
  }
  for (const e of existsSync(join(ROOT, LINKS)) ? readdirSync(join(ROOT, LINKS)) : [])
    if (!skills.includes(e)) problems.push(`${LINKS}/${e} links to no skill in ${SKILLS}/`);

  // AGENTS.md lists the skills an agent needs most. Each row must name a real one.
  const table = readFileSync(join(ROOT, 'AGENTS.md'), 'utf8').split(/^## /m).find(s => s.startsWith('Skills')) ?? '';
  for (const m of table.matchAll(/^\| `([^`]+)` \|/gm)) if (!skills.includes(m[1])) problems.push(`AGENTS.md lists the skill ${m[1]}, which is not in ${SKILLS}/`);

  return { skills, problems };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { skills, problems } = checkSkills();
  console.log(`skills: ${skills.length} in ${SKILLS}/${problems.length ? '' : ', ok'}`);
  for (const p of problems) console.log('  ! ' + p);
  process.exit(problems.length ? 1 : 0);
}
