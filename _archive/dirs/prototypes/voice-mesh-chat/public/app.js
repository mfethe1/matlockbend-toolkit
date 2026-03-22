const els = {
  conversationId: document.getElementById('conversationId'),
  agentMode: document.getElementById('agentMode'),
  sttMode: document.getElementById('sttMode'),
  startBtn: document.getElementById('startBtn'),
  stopBtn: document.getElementById('stopBtn'),
  sendBtn: document.getElementById('sendBtn'),
  speakToggleBtn: document.getElementById('speakToggleBtn'),
  transcript: document.getElementById('transcript'),
  feed: document.getElementById('feed'),
};

let recognition;
let mediaRecorder;
let audioChunks = [];
let autoSpeak = true;

function addFeed(type, who, text, ts = new Date().toISOString()) {
  const div = document.createElement('div');
  div.className = `msg ${type}`;
  div.innerHTML = `<div class="meta">${who} • ${new Date(ts).toLocaleTimeString()}</div><div>${text}</div>`;
  els.feed.prepend(div);
}

function speak(text) {
  if (!autoSpeak || !('speechSynthesis' in window)) return;
  const utter = new SpeechSynthesisUtterance(text);
  utter.rate = 1;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utter);
}

async function sendTurn(text) {
  const res = await fetch('/api/turn', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text,
      conversation_id: els.conversationId.value.trim(),
      agent_mode: els.agentMode.value,
    }),
  });

  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Failed to send turn');
}

async function transcribeBackend(blob) {
  const form = new FormData();
  form.append('audio', blob, 'mic.webm');
  const res = await fetch('/api/transcribe', { method: 'POST', body: form });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Transcription failed');
  return data.transcript;
}

function setupBrowserRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) throw new Error('SpeechRecognition not supported in this browser');

  recognition = new SR();
  recognition.lang = 'en-US';
  recognition.interimResults = true;
  recognition.continuous = true;

  recognition.onresult = (event) => {
    let finalText = '';
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const result = event.results[i];
      if (result.isFinal) finalText += result[0].transcript + ' ';
    }
    if (finalText.trim()) els.transcript.value = `${els.transcript.value} ${finalText}`.trim();
  };
}

async function startBackendRecording() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
  audioChunks = [];

  mediaRecorder.ondataavailable = (event) => {
    if (event.data.size > 0) audioChunks.push(event.data);
  };

  mediaRecorder.onstop = async () => {
    const blob = new Blob(audioChunks, { type: 'audio/webm' });
    try {
      const transcript = await transcribeBackend(blob);
      els.transcript.value = `${els.transcript.value} ${transcript}`.trim();
    } catch (err) {
      addFeed('agent', 'system', `Transcription error: ${err.message}`);
    }
    stream.getTracks().forEach((t) => t.stop());
  };

  mediaRecorder.start(500);
}

function stopBackendRecording() {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
}

els.startBtn.onclick = async () => {
  try {
    els.startBtn.disabled = true;
    els.stopBtn.disabled = false;

    if (els.sttMode.value === 'browser') {
      if (!recognition) setupBrowserRecognition();
      recognition.start();
    } else {
      await startBackendRecording();
    }
  } catch (err) {
    addFeed('agent', 'system', `Start failed: ${err.message}`);
    els.startBtn.disabled = false;
    els.stopBtn.disabled = true;
  }
};

els.stopBtn.onclick = () => {
  if (els.sttMode.value === 'browser') {
    recognition?.stop();
  } else {
    stopBackendRecording();
  }
  els.startBtn.disabled = false;
  els.stopBtn.disabled = true;
};

els.sendBtn.onclick = async () => {
  const text = els.transcript.value.trim();
  if (!text) return;

  try {
    await sendTurn(text);
    addFeed('user', 'you', text);
    els.transcript.value = '';
  } catch (err) {
    addFeed('agent', 'system', `Send error: ${err.message}`);
  }
};

els.speakToggleBtn.onclick = () => {
  autoSpeak = !autoSpeak;
  els.speakToggleBtn.textContent = autoSpeak ? '🔊 Auto Speak: ON' : '🔇 Auto Speak: OFF';
};

const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
const ws = new WebSocket(`${protocol}://${location.host}/ws`);
ws.onmessage = (evt) => {
  const data = JSON.parse(evt.data);

  if (data.type === 'agent_turn') {
    const event = data.event || {};
    const who = event.sender || data.subject || 'agent';
    const text = event.text || '(no text)';
    addFeed('agent', who, text, event.timestamp);
    speak(text);
  }

  if (data.type === 'user_turn') {
    const event = data.event || {};
    addFeed('user', 'you', event.text || '', event.timestamp);
  }
};
