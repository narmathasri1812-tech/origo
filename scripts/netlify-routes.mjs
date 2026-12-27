import { writeFileSync } from 'node:fs';

const origin = process.env.BACKEND_ORIGIN;
if (!origin) {
  console.warn('Publishing public preview. Set BACKEND_ORIGIN and redeploy to enable accounts and AI.');
  writeFileSync('frontend/dist/backend-unavailable.json', JSON.stringify({message:'Accounts and AI are not available yet. Backend setup is in progress.'}));
  writeFileSync('frontend/dist/_redirects', '/api/* /backend-unavailable.json 200!\n/* /index.html 200\n');
  process.exit(0);
}
const url = new URL(origin);
if (url.protocol !== 'https:' || url.pathname !== '/' || url.search || url.hash || url.username || url.password) {
  throw new Error('BACKEND_ORIGIN must be an HTTPS origin without a path or credentials.');
}
writeFileSync('frontend/dist/_redirects',
  '/api/* ' + url.origin + '/api/:splat 200!\n/* /index.html 200\n');
