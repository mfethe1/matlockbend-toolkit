const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const cors = require('cors');

const app = express();
app.use(cors());
app.use(express.json());

const server = http.createServer(app);
const io = new Server(server, {
  cors: {
    origin: '*',
    methods: ['GET', 'POST']
  }
});

const workers = new Map(); // Store connected workers
const tasks = new Map(); // Store task status

io.on('connection', (socket) => {
  console.log('Client connected:', socket.id);

  // Worker registration
  socket.on('register', (data) => {
    workers.set(socket.id, { ...data, status: 'idle', lastSeen: Date.now() });
    console.log(`Worker registered: ${data.id} (${socket.id})`);
    io.emit('workers-update', Array.from(workers.values()));
  });

  // Handle task updates
  socket.on('task-start', (data) => {
    const worker = workers.get(socket.id);
    if (worker) {
      worker.status = 'busy';
      worker.currentTask = data.taskId;
      io.emit('workers-update', Array.from(workers.values()));
    }
  });

  socket.on('task-complete', (data) => {
    const worker = workers.get(socket.id);
    if (worker) {
      worker.status = 'idle';
      delete worker.currentTask;
      console.log(`Task ${data.taskId} completed by ${data.id}`);
      io.emit('workers-update', Array.from(workers.values()));
      // Emit task result to dashboard if needed
      io.emit('task-result', data);
    }
  });

  socket.on('task-error', (data) => {
    const worker = workers.get(socket.id);
    if (worker) {
      worker.status = 'error';
      console.error(`Task error from ${data.id}:`, data.error);
      io.emit('workers-update', Array.from(workers.values()));
    }
  });

  socket.on('disconnect', () => {
    if (workers.has(socket.id)) {
      console.log(`Worker disconnected: ${workers.get(socket.id).id}`);
      workers.delete(socket.id);
      io.emit('workers-update', Array.from(workers.values()));
    }
  });
});

// API endpoint to trigger scraping
app.post('/api/scrape', (req, res) => {
  const { url } = req.body;
  if (!url) return res.status(400).json({ error: 'URL required' });

  // Find an idle worker
  const availableWorker = Array.from(workers.entries()).find(([_, w]) => w.status === 'idle');

  if (availableWorker) {
    const [socketId, worker] = availableWorker;
    const taskId = Date.now().toString(); // Simple ID
    
    io.to(socketId).emit('scrape-task', { id: taskId, url });
    res.json({ message: 'Task assigned', taskId, workerId: worker.id });
  } else {
    res.status(503).json({ error: 'No available workers' });
  }
});

const PORT = process.env.PORT || 3001;
server.listen(PORT, () => {
  console.log(`Coordinator running on port ${PORT}`);
});
