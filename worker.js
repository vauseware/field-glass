import { categories } from './reports.js';

const empty = status => new Response(null, { status });
const line = (s, max) => typeof s === 'string' && s.length <= max && !/[\r\n\0]/.test(s);

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== '/api/report') return empty(404);
    if (request.method !== 'POST') return empty(405);
    if (request.headers.get('Origin') !== url.origin) return empty(403);
    if (request.headers.get('Content-Type') !== 'application/json') return empty(415);
    const size = Number(request.headers.get('Content-Length'));
    if (!size || size > 24576) return empty(413);
    if (!env.REPORT_TO) return empty(503);
    const key = request.headers.get('CF-Connecting-IP') || 'local';
    if (!(await env.REPORT_LIMIT.limit({ key })).success) return empty(429);
    const { category, message, email, location, link, device } = await request.json().catch(() => null) ?? {};
    if (!categories.includes(category) || typeof message !== 'string' || !message.trim() || message.length > 3000 ||
        !line(email, 254) || (email && !/^[^\s@]+@[^\s@]+$/.test(email)) ||
        !line(location, 1024) || !line(device, 1024) || !line(link, 256) ||
        !/^#[\w:,=@.-]*$/.test(link)) return empty(400);
    try {
      await env.EMAIL.send({
        from: 'reports@vause.io', to: env.REPORT_TO,
        subject: `Field Glass · ${category}`,
        text: [location, 'https://fieldglass.vause.io/' + link, device, email && 'Contact: ' + email,
          '', message.trim()].join('\n'),
      });
      return empty(204);
    } catch {
      return empty(502);
    }
  },
};
