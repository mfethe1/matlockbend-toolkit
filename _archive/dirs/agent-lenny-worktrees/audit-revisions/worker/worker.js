const io = require('socket.io-client');
const axios = require('axios');
const cheerio = require('cheerio');
const os = require('os');

// Configuration
const MASTER_URL = process.env.MASTER_URL || 'http://localhost:3001'; // Replace with Tailscale IP of bidcraft server
const NODE_ID = process.env.NODE_ID || os.hostname();

console.log(`Starting worker ${NODE_ID}, connecting to ${MASTER_URL}`);

const socket = io(MASTER_URL);

socket.on('connect', () => {
  console.log('Connected to master');
  socket.emit('register', { id: NODE_ID, status: 'idle' });
});

socket.on('scrape-task', async (task) => {
  console.log(`Received task: ${task.url}`);
  socket.emit('task-start', { id: NODE_ID, taskId: task.id });

  try {
    const response = await axios.get(task.url);
    const $ = cheerio.load(response.data);
    const title = $('title').text();
    
    console.log(`Scraped: ${title}`);
    socket.emit('task-complete', { 
      id: NODE_ID, 
      taskId: task.id, 
      data: { title, htmlLength: response.data.length } 
    });
  } catch (error) {
    console.error(`Error scraping ${task.url}:`, error.message);
    socket.emit('task-error', { 
      id: NODE_ID, 
      taskId: task.id, 
      error: error.message 
    });
  }
});

socket.on('disconnect', () => {
  console.log('Disconnected from master');
});
