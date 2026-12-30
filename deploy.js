const https = require('https');
const fs = require('fs');
const path = require('path');

const token = process.env.CLOUDFLARE_API_TOKEN;
const accountId = process.env.CLOUDFLARE_ACCOUNT_ID;
const subdomain = process.env.CLOUDFLARE_WORKER_NAME || 'ai-nav-site';

if (!token || !accountId) {
  console.error('Missing CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID environment variable.');
  console.error('Set both before running: node deploy.js');
  process.exit(1);
}

// Read worker code
const workerPath = path.join(__dirname, 'worker.js');
const workerCode = fs.readFileSync(workerPath, 'utf8');

const payload = JSON.stringify({
  body: workerCode,
  compatibility_date: '2024-01-01',
  migrations: [],
  metadata: {
    format: 'service-worker',
    module: true
  },
  name: subdomain
});

console.log('Deploying worker to Cloudflare...');
console.log(`Subdomain: ${subdomain}.workers.dev`);

const req = https.request({
  hostname: 'api.cloudflare.com',
  path: `/client/v4/accounts/${accountId}/workers/scripts/${subdomain}`,
  method: 'PUT',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(payload)
  }
}, (res) => {
  let data = '';
  res.on('data', chunk => data += chunk);
  res.on('end', () => {
    console.log('Status:', res.statusCode);
    console.log('Response:', data);
    if (res.statusCode === 200) {
      console.log('\n✅ 部署成功!');
      console.log(`🌐 网站地址: https://${subdomain}.workers.dev`);
      console.log('请在浏览器中打开查看效果!');
    }
  });
});

req.on('error', (e) => console.error('Error:', e.message));
req.write(payload);
req.end();
