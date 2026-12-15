// The Claude Code path for several battles at once. It uses no skill, plugin or agent from outside this repo.
// Codex and other agents have no Workflow tool: they work battle-pipeline one issue per session (battle-start).
// Each role is a plain general-purpose agent that reads only the Contract and its own section of the skill.
// Research runs on Opus. Review runs on Fable, so a different model checks the PR from the one that wrote the note.
// If a run stops part way, resume it with the Workflow tool's resumeFromRunId, the same script and the same args.
// Do not start a new run over the same issues: it would research, build and review them again.
export const meta = {
  name: 'battle-loop',
  description: 'Research and build Field Glass battles from GitHub issues (Opus research, build and fix; Fable review).',
  whenToUse: 'Claude Code only. Run the next loop from the pinned Battle queue issue. args: { issues: [<issue numbers>] }, one battle per war per loop. Resume a stopped run with resumeFromRunId.',
  phases: [
    { title: 'Research', detail: 'one Opus agent per issue posts the note and verdict', model: 'opus' },
    { title: 'Build', detail: 'one Opus agent per fitting battle opens a PR', model: 'opus' },
    { title: 'Review', detail: 'a Fable agent checks the PR against the note', model: 'fable' },
    { title: 'Fix', detail: 'an Opus agent fixes wrong and unsupported findings', model: 'opus' },
  ],
}

const SKILL = '.claude/skills/battle-pipeline/SKILL.md'
const AGENT = 'general-purpose'
const issues = args?.issues ?? []
if (!issues.length) throw new Error('battle-loop needs args.issues, the issue numbers to run')

const VERDICT = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    verdict: { type: 'string', enum: ['fits', 'fits with engine work', 'does not fit'] },
    summary: { type: 'string' },
  },
  required: ['id', 'verdict', 'summary'],
}
const BUILT = {
  type: 'object',
  properties: {
    pr: { type: 'string', description: 'the PR URL, or empty if none was opened' },
    branch: { type: 'string' },
    shots: { type: 'array', items: { type: 'string' } },
    gaps: { type: 'array', items: { type: 'string' } },
  },
  required: ['pr', 'branch', 'shots', 'gaps'],
}
const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: { where: { type: 'string' }, claim: { type: 'string' }, note: { type: 'string' }, severity: { type: 'string', enum: ['wrong', 'unsupported', 'nit'] } },
        required: ['where', 'claim', 'note', 'severity'],
      },
    },
  },
  required: ['findings'],
}

const brief = role => `Read the "Contract" section and the "${role}" section of ${SKILL}, and follow them. ` +
  `Do not read the rest of that file or any other skill unless your section names it. ` +
  `Do not start agents, subagents or workflows of your own: do the work yourself. Work from the repo root.`

const results = await pipeline(
  issues,
  n => agent(`${brief('Research')} Your issue is #${n}. Return the battle id, the verdict you posted, and a two-sentence summary.`,
    { label: `research #${n}`, phase: 'Research', model: 'opus', agentType: AGENT, schema: VERDICT }),
  (r, n) => {
    if (r.verdict !== 'fits') { log(`#${n} ${r.id}: ${r.verdict}, left for Dave`); return { n, ...r } }
    return agent(`${brief('Build')} Your issue is #${n}, battle id \`${r.id}\`. Return the PR URL, the branch, the absolute paths of the shots to show Dave, and the open gaps.`,
      { label: `build ${r.id}`, phase: 'Build', model: 'opus', agentType: AGENT, isolation: 'worktree', schema: BUILT })
      .then(b => ({ n, ...r, ...b }))
  },
  b => {
    if (!b.pr) return b
    return agent(`${brief('Review')} The PR is ${b.pr}, for issue #${b.n}, battle id \`${b.id}\`. Return your findings.`,
      { label: `review ${b.id}`, phase: 'Review', model: 'fable', agentType: AGENT, schema: FINDINGS })
      .then(v => ({ ...b, findings: v.findings }))
  },
  b => {
    const real = (b.findings ?? []).filter(f => f.severity !== 'nit')
    if (!real.length) return b
    return agent(`${brief('Fix')} The PR is ${b.pr} on branch \`${b.branch}\`, issue #${b.n}. Check out that branch first. The findings:\n${JSON.stringify(real, null, 1)}\nReturn the PR URL, the branch, the shots you retook, and the gaps still open.`,
      { label: `fix ${b.id}`, phase: 'Fix', model: 'opus', agentType: AGENT, isolation: 'worktree', schema: BUILT })
      .then(f => ({ ...b, fixed: f }))
  },
)

return results.map((r, i) => r ?? { n: issues[i], failed: true })
