import http from 'node:http';

const port = process.env.PORT || 8787;

const json = (res, body, status = 200) => {
  res.writeHead(status, { 'content-type': 'application/json' });
  res.end(JSON.stringify(body));
};

const server = http.createServer((req, res) => {
  if (req.url === '/health') return json(res, { ok: true, service: 'presence-api' });
  if (req.url === '/presence') return json(res, { gateways: [], generated_at: new Date().toISOString() });
  if (req.url === '/tasks') return json(res, { tasks: [], generated_at: new Date().toISOString() });
  if (req.url === '/metrics') return json(res, { series: {}, generated_at: new Date().toISOString() });
  if (req.url === '/events') return json(res, { events: [], generated_at: new Date().toISOString() });
  return json(res, { error: 'not_found' }, 404);
});

server.listen(port, () => {
  console.log(`presence-api listening on :${port}`);
});
