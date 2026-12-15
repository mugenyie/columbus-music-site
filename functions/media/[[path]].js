// Serves files in /media/ in pieces ("byte ranges") when a browser asks for part of a file.
// Safari on iPhone and iPad only plays a video when the server can do this; Cloudflare's
// static file hosting always sends the whole file, so without this the intro never plays.

const CACHE = 'public, max-age=2592000';

export async function onRequest({ request, env }) {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('Method not allowed', { status: 405, headers: { Allow: 'GET, HEAD' } });
  }

  // Fetch the whole file from the site's own files (without the Range header).
  const asset = await env.ASSETS.fetch(new Request(request.url, { method: 'GET' }));
  if (!asset.ok) return asset;

  const headers = new Headers(asset.headers);
  headers.set('Accept-Ranges', 'bytes');
  headers.set('Cache-Control', CACHE);

  // HEAD: details only, no body.
  if (request.method === 'HEAD') {
    headers.delete('Content-Length');
    return new Response(null, { status: 200, headers });
  }

  const body = await asset.arrayBuffer();
  const size = body.byteLength;
  const range = request.headers.get('Range');
  const m = range && /^bytes=(\d*)-(\d*)$/.exec(range.trim());

  if (!m || (m[1] === '' && m[2] === '')) {
    // No (usable) range asked for: send the whole file, saying that pieces are supported.
    headers.set('Content-Length', String(size));
    return new Response(body, { status: 200, headers });
  }

  let start, end;
  if (m[1] === '') {                       // "bytes=-500": the last 500 bytes
    start = Math.max(0, size - Number(m[2]));
    end = size - 1;
  } else {                                 // "bytes=100-" or "bytes=100-199"
    start = Number(m[1]);
    end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1);
  }

  if (start >= size || start > end) {
    headers.set('Content-Range', `bytes */${size}`);
    headers.delete('Content-Length');
    return new Response(null, { status: 416, headers });
  }

  headers.set('Content-Range', `bytes ${start}-${end}/${size}`);
  headers.set('Content-Length', String(end - start + 1));
  return new Response(body.slice(start, end + 1), { status: 206, headers });
}
