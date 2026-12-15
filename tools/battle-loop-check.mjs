// Dry run of .claude/workflows/battle-loop.js with fake agents. It runs the real script body, records every
// agent call, and checks the models, the agent type and what each role reads. It spends no tokens.
// Run: node tools/battle-loop-check.mjs [--trace]. npm run check runs it too.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { outside } from './skills-check.mjs';

const PATH = fileURLToPath(new URL('../.claude/workflows/battle-loop.js', import.meta.url));

// The Workflow tool runs the body as an async function with these hooks in scope.
function load(src) {
  const body = src.replace(/^export const meta =/m, 'const meta =');
  const AsyncFunction = (async () => {}).constructor;
  return new AsyncFunction('args', 'agent', 'pipeline', 'parallel', 'phase', 'log', 'budget', body + '\n');
}

// Fake runtime. `answer(role, prompt)` returns what the fake agent gives back for that role.
async function run(src, issues, answer) {
  const calls = [], logs = [];
  const agent = async (prompt, opts = {}) => {
    calls.push({ prompt, ...opts });
    return answer(opts.phase, prompt, opts);
  };
  const pipeline = (items, ...stages) => Promise.all(items.map(async (item, i) => {
    let v = item;
    try { for (const s of stages) v = await s(v, item, i); return v; } catch { return null; }
  }));
  const parallel = thunks => Promise.all(thunks.map(t => t().catch(() => null)));
  const out = await load(src)({ issues }, agent, pipeline, parallel, () => {}, m => logs.push(m), { total: null });
  return { out, calls, logs };
}

// Issue 1 fits and has a wrong finding; 2 does not fit; 3 fits with only nits; 4 fits but Build opens no PR.
const IDS = { 1: 'alpha', 2: 'beta', 3: 'gamma', 4: 'delta' };
function answer(role, prompt) {
  const n = Number(prompt.match(/#(\d+)/)?.[1]);
  if (role === 'Research') return { id: IDS[n], verdict: n === 2 ? 'does not fit' : 'fits', summary: 's' };
  if (role === 'Build') return { pr: n === 4 ? '' : `https://example/pr/${n}`, branch: `feat/${IDS[n]}`, shots: [], gaps: [] };
  if (role === 'Review') return { findings: [{ where: 'c1', claim: 'x', note: 'y', severity: n === 3 ? 'nit' : 'wrong' }] };
  if (role === 'Fix') return { pr: `https://example/pr/${n}`, branch: `feat/${IDS[n]}`, shots: [], gaps: [] };
  throw new Error(`no phase on an agent call: ${role}`);
}

export async function checkBattleLoop({ trace = false } = {}) {
  const src = readFileSync(PATH, 'utf8');
  assert.ok(!/poteto|pstack/i.test(src), 'battle-loop.js names no poteto path or pstack agent');
  const { out, calls, logs } = await run(src, [1, 2, 3, 4], answer);
  if (trace) for (const c of calls) console.log(`${c.phase.padEnd(8)} ${c.model.padEnd(5)} ${c.agentType} ${c.isolation ?? '-'}  ${c.label}\n         ${c.prompt.split('\n')[0]}`);

  const MODEL = { Research: 'opus', Build: 'opus', Review: 'fable', Fix: 'opus' };
  for (const c of calls) {
    assert.equal(c.model, MODEL[c.phase], `${c.label} runs on ${MODEL[c.phase]}`);
    assert.equal(c.agentType, 'general-purpose', `${c.label} is a plain general-purpose agent`);
    assert.match(c.prompt, new RegExp(`"Contract" section and the "${c.phase}" section`), `${c.label} reads the Contract and its own section`);
    assert.match(c.prompt, /Do not start agents, subagents or workflows/, `${c.label} may not start nested agents or workflows`);
    assert.ok(!/poteto/i.test(c.prompt), `${c.label} prompt names no poteto skill`);
    assert.deepEqual(outside(c.prompt, { own: new Set() }), [], `${c.label} prompt names no skill, plugin or command from outside the repo`);
  }
  const by = p => calls.filter(c => c.phase === p).map(c => c.label);
  assert.deepEqual(by('Research'), ['research #1', 'research #2', 'research #3', 'research #4'], 'one research per issue');
  assert.deepEqual(by('Build'), ['build alpha', 'build gamma', 'build delta'], 'a battle that does not fit is not built');
  assert.deepEqual(by('Review'), ['review alpha', 'review gamma'], 'no review without a PR');
  assert.deepEqual(by('Fix'), ['fix alpha'], 'Fix is skipped when Review finds only nits');
  assert.ok(logs.some(l => l.includes('beta') && l.includes('does not fit')), 'the run logs a battle left for Dave');
  assert.equal(out.length, 4, 'one result per issue');
  assert.ok(out[0].fixed && !out[2].fixed, 'results carry the fix');

  await assert.rejects(run(src, [], answer), /needs args\.issues/, 'a run without issues stops at once');
  return calls.length;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const n = await checkBattleLoop({ trace: process.argv.includes('--trace') });
  console.log(`battle-loop dry run: ${n} agent calls, all checks pass`);
}
