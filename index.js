/**
 * Root index.js forwarding to / reflecting static/index.js
 */
const fs = require('fs');
const path = require('path');
const http = require('http');

const PORT = process.env.UI_PORT || 3000;
const STATIC_DIR = path.join(__dirname, 'static');

const server = http.createServer((req, res) => {
  let filePath = path.join(STATIC_DIR, req.url === '/' ? 'index.html' : req.url);
  const ext = path.extname(filePath);
  const contentTypes = {
    '.html': 'text/html',
    '.js': 'text/javascript',
    '.css': 'text/css',
    '.json': 'application/json',
  };

  fs.readFile(filePath, (err, content) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain' });
      res.end('Not Found');
    } else {
      res.writeHead(200, { 'Content-Type': contentTypes[ext] || 'text/plain' });
      res.end(content, 'utf-8');
    }
  });
});

if (require.main === module) {
  server.listen(PORT, () => {
    console.log(`UI Test Server running at http://localhost:${PORT}`);
    console.log(`Proxying/calling FastAPI backend on http://localhost:8001`);
  });
}

module.exports = server;
