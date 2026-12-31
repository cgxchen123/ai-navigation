import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import worker from '../worker.js';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const normalize = (text) => text.replace(/\r\n/g, '\n');
const indexHtml = normalize(readFileSync(join(root, 'index.html'), 'utf8'));

for (const path of ['/', '/index.html', '/some/route']) {
  const response = await worker.fetch(new Request(`https://example.com${path}`));
  const body = await response.text();
  if (response.status !== 200) {
    throw new Error(`${path}: unexpected status ${response.status}`);
  }
  if (response.headers.get('content-type') !== 'text/html; charset=utf-8') {
    throw new Error(`${path}: unexpected content-type ${response.headers.get('content-type')}`);
  }
  if (normalize(body) !== indexHtml) {
    throw new Error(`${path}: worker.js response differs from index.html; run python scripts/build_worker.py`);
  }
}

const toolCount = (indexHtml.match(/\{name:'/g) || []).length;
console.log(`OK: worker.js serves index.html on all routes (${toolCount} tools)`);
