// Tests for the AI proxy (netlify/functions/ai.mjs). Run: node --test tests/
const test = require('node:test');
const assert = require('node:assert');

process.env.URL = 'https://app.example';
let handler, config;
test.before(async () => { ({ default: handler, config } = await import('../netlify/functions/ai.mjs')); });

let sent;
global.fetch = async (url, opts) => {
  sent = JSON.parse(opts.body);
  return { ok: true, json: async () => ({ content: [{ type: 'text', text: 'hi' }], usage: {} }) };
};

const post = async (body, origin = 'https://app.example') => {
  const r = await handler(new Request('https://app.example/api/ai', { method: 'POST', headers: { origin }, body: JSON.stringify(body) }));
  return { statusCode: r.status, body: await r.text() };
};
const img = (extra = {}) => ({ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: 'AAAA', ...extra } });
const txt = { type: 'text', text: 'Read this flyer' };

test('plain text prompt works and only content comes back', async () => {
  const r = await post({ max_tokens: 99999, messages: [{ role: 'user', content: 'hello' }] });
  assert.strictEqual(r.statusCode, 200);
  assert.deepStrictEqual(JSON.parse(r.body), { content: [{ type: 'text', text: 'hi' }] });
  assert.strictEqual(sent.max_tokens, 2000);
  assert.strictEqual(sent.model, 'claude-haiku-4-5-20251001');
});

test('one photo plus text is allowed', async () => {
  const r = await post({ messages: [{ role: 'user', content: [img(), txt] }] });
  assert.strictEqual(r.statusCode, 200);
  assert.strictEqual(sent.messages[0].content[0].type, 'image');
  assert.strictEqual(sent.messages[0].content[1].text, 'Read this flyer');
});

test('bad image requests are refused', async () => {
  const bad = [
    [img(), img(), txt],                          // two photos
    [img()],                                      // no text
    [img({ media_type: 'application/pdf' }), txt],// wrong type
    [img({ type: 'url', url: 'http://x' }), txt], // not base64
    [img({ data: 'A'.repeat(4 * 1024 * 1024 + 1) }), txt], // too big
    [txt, { type: 'tool_use', id: 'x' }]          // other part types
  ];
  for (const content of bad) {
    const r = await post({ messages: [{ role: 'user', content }] });
    assert.strictEqual(r.statusCode, 400);
  }
});

test('other websites are refused', async () => {
  const r = await post({ messages: [{ role: 'user', content: 'hello' }] }, 'https://evil.example');
  assert.strictEqual(r.statusCode, 403);
});

test('one address can only send so many requests', () => {
  assert.strictEqual(config.path, '/api/ai');
  assert.ok(config.rateLimit.windowLimit <= 20);
  assert.ok(config.rateLimit.windowSize <= 180); // Netlify's maximum
  assert.deepStrictEqual(config.rateLimit.aggregateBy, ['ip', 'domain']);
});
