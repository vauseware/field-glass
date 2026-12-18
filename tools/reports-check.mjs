import assert from 'node:assert/strict';
import worker from '../worker.js';

const sent = [];
const env = {
  REPORT_TO: 'owner@example.org',
  REPORT_LIMIT: { limit: async () => ({ success: true }) },
  EMAIL: { send: async mail => sent.push(mail) },
};
const report = {
  category: 'Historical accuracy', message: 'Check the date.', email: '',
  location: 'Yorktown', link: '#yorktown@1781-10-14T20:00:03', device: 'Chrome',
};
async function submit(fields, bindings = env, origin = 'https://fieldglass.vause.io') {
  const body = JSON.stringify({ ...report, ...fields });
  const headers = { origin, 'Content-Type': 'application/json', 'Content-Length': String(Buffer.byteLength(body)) };
  return (await worker.fetch(new Request('https://fieldglass.vause.io/api/report', { method: 'POST', headers, body }), bindings)).status;
}
assert.equal(await submit({ to: 'other@example.org' }), 204);
assert.equal(sent[0].to, env.REPORT_TO);
assert.ok(sent[0].text.includes('https://fieldglass.vause.io/' + report.link));
assert.equal(await submit({ message: '  ' }), 400);
assert.equal(await submit({ category: 'Unknown' }), 400);
assert.equal(await submit({ email: 'a@b.co\nCc: c@d.co' }), 400);
assert.equal(await submit({ message: 'x'.repeat(25000) }), 413);
assert.equal(await submit({}, env, 'https://example.org'), 403);
assert.equal(await submit({}, { ...env, REPORT_TO: '' }), 503);
assert.equal(await submit({}, { ...env, REPORT_LIMIT: { limit: async () => ({ success: false }) } }), 429);
assert.equal(await submit({}, { ...env, EMAIL: { send: async () => { throw new Error(); } } }), 502);
assert.equal(sent.length, 1);
