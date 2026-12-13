// Proxies Dad Tracker's AI requests to Claude.
// The server decides the model and the size limits, so the browser can only
// send a prompt. Calls from other websites are refused.

const MODEL = 'claude-haiku-4-5-20251001';
const MAX_TOKENS_CAP = 1200;
const MAX_PROMPT_CHARS = 6000;

function allowedOrigins() {
  // Netlify sets URL (the main site) and DEPLOY_PRIME_URL (branch/preview deploys).
  // ALLOWED_ORIGINS can add more, comma-separated (for example http://localhost:8888).
  const extra = (process.env.ALLOWED_ORIGINS || '').split(',');
  return [process.env.URL, process.env.DEPLOY_PRIME_URL, ...extra]
    .map(o => (o || '').trim().replace(/\/$/, ''))
    .filter(Boolean);
}

function reply(statusCode, origin, body) {
  const headers = { 'Content-Type': 'application/json', 'Vary': 'Origin' };
  if (origin) {
    headers['Access-Control-Allow-Origin'] = origin;
    headers['Access-Control-Allow-Headers'] = 'Content-Type';
    headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS';
  }
  return { statusCode, headers, body: body === '' ? '' : JSON.stringify(body) };
}

exports.handler = async (event) => {
  const origin = (event.headers.origin || event.headers.Origin || '').replace(/\/$/, '');
  const allowed = allowedOrigins();
  // Same-site requests from the app always send an Origin header on POST.
  const originOk = origin !== '' && allowed.includes(origin);

  if (event.httpMethod === 'OPTIONS') {
    return originOk ? reply(204, origin, '') : reply(403, null, { error: 'Origin not allowed' });
  }
  if (event.httpMethod !== 'POST') {
    return reply(405, originOk ? origin : null, { error: 'Method not allowed' });
  }
  if (!originOk) {
    return reply(403, null, { error: 'Origin not allowed' });
  }

  let body;
  try {
    body = JSON.parse(event.body || '{}');
  } catch {
    return reply(400, origin, { error: 'Invalid JSON' });
  }

  // Accept exactly one user message with plain text.
  const messages = body.messages;
  const ok = Array.isArray(messages) && messages.length === 1 &&
    messages[0].role === 'user' && typeof messages[0].content === 'string' &&
    messages[0].content.length > 0 && messages[0].content.length <= MAX_PROMPT_CHARS;
  if (!ok) {
    return reply(400, origin, { error: 'Invalid request' });
  }

  const requested = Number(body.max_tokens) || MAX_TOKENS_CAP;
  const maxTokens = Math.min(Math.max(1, Math.floor(requested)), MAX_TOKENS_CAP);

  try {
    const response = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': process.env.ANTHROPIC_API_KEY,
        'anthropic-version': '2023-06-01'
      },
      body: JSON.stringify({
        model: MODEL,
        max_tokens: maxTokens,
        messages: [{ role: 'user', content: messages[0].content }]
      })
    });
    const data = await response.json();
    if (!response.ok) {
      return reply(502, origin, { error: 'AI service error' });
    }
    return reply(200, origin, { content: data.content });
  } catch (err) {
    return reply(500, origin, { error: 'AI request failed' });
  }
};
