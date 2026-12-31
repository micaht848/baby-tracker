// Proxies Dad Tracker's AI requests to Claude.
// The server decides the model and the size limits, so the browser can only
// send a prompt (and, for "snap a flyer", one photo). Calls from other
// websites are refused.

const MODEL = 'claude-haiku-4-5-20251001';
const MAX_TOKENS_CAP = 2000;
const MAX_PROMPT_CHARS = 6000;
const MAX_IMAGE_BASE64 = 4 * 1024 * 1024; // about 3 MB of image; the app shrinks photos first
const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];

function allowedOrigins() {
  // Netlify sets URL (the main site) and DEPLOY_PRIME_URL (branch/preview deploys).
  // ALLOWED_ORIGINS can add more, comma-separated (for example http://localhost:8888).
  const extra = (process.env.ALLOWED_ORIGINS || '').split(',');
  return [process.env.URL, process.env.DEPLOY_PRIME_URL, ...extra]
    .map(o => (o || '').trim().replace(/\/$/, ''))
    .filter(Boolean);
}

function reply(status, origin, body) {
  const headers = { 'Content-Type': 'application/json', 'Vary': 'Origin' };
  if (origin) {
    headers['Access-Control-Allow-Origin'] = origin;
    headers['Access-Control-Allow-Headers'] = 'Content-Type';
    headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS';
  }
  return new Response(body === '' ? null : JSON.stringify(body), { status, headers });
}

// The message content is either plain text, or a list with exactly one text
// part and at most one base64 image. Returns the cleaned content or null.
function cleanContent(content) {
  const okText = t => typeof t === 'string' && t.length > 0 && t.length <= MAX_PROMPT_CHARS;
  if (typeof content === 'string') return okText(content) ? content : null;
  if (!Array.isArray(content) || content.length < 1 || content.length > 2) return null;
  const texts = content.filter(p => p && p.type === 'text');
  const images = content.filter(p => p && p.type === 'image');
  if (texts.length !== 1 || images.length > 1 || texts.length + images.length !== content.length) return null;
  if (!okText(texts[0].text)) return null;
  const out = [];
  if (images.length) {
    const src = images[0].source || {};
    if (src.type !== 'base64' || !IMAGE_TYPES.includes(src.media_type) ||
        typeof src.data !== 'string' || src.data.length === 0 || src.data.length > MAX_IMAGE_BASE64) return null;
    out.push({ type: 'image', source: { type: 'base64', media_type: src.media_type, data: src.data } });
  }
  out.push({ type: 'text', text: texts[0].text });
  return out;
}

// At most 20 requests every 3 minutes from one internet address; more get a 429 from Netlify.
export const config = {
  path: '/api/ai',
  rateLimit: { windowLimit: 20, windowSize: 180, aggregateBy: ['ip', 'domain'] }
};

export default async (req) => {
  const origin = (req.headers.get('origin') || '').replace(/\/$/, '');
  const allowed = allowedOrigins();
  // Same-site requests from the app always send an Origin header on POST.
  const originOk = origin !== '' && (origin === new URL(req.url).origin || allowed.includes(origin));

  if (req.method === 'OPTIONS') {
    return originOk ? reply(204, origin, '') : reply(403, null, { error: 'Origin not allowed' });
  }
  if (req.method !== 'POST') {
    return reply(405, originOk ? origin : null, { error: 'Method not allowed' });
  }
  if (!originOk) {
    return reply(403, null, { error: 'Origin not allowed' });
  }

  let body;
  try {
    body = JSON.parse(await req.text() || '{}');
  } catch {
    return reply(400, origin, { error: 'Invalid JSON' });
  }

  // Accept exactly one user message.
  const messages = body && body.messages;
  const content = Array.isArray(messages) && messages.length === 1 && messages[0].role === 'user'
    ? cleanContent(messages[0].content) : null;
  if (!content) {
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
        messages: [{ role: 'user', content }]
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
