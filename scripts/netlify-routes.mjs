import { writeFileSync } from 'node:fs';

const origin = process.env.BACKEND_ORIGIN;
if (!origin) throw new Error('Set BACKEND_ORIGIN to the HTTPS Render service origin in Netlify.');
const url = new URL(origin);
if (url.protocol !== 'https:' || url.pathname !== '/' || url.search || url.hash || url.username || url.password) {
  throw new Error('BACKEND_ORIGIN must be an HTTPS origin without a path or credentials.');
}
writeFileSync('frontend/dist/_redirects',
  '/api/* ' + url.origin + '/api/:splat 200!\n/* /index.html 200\n');
