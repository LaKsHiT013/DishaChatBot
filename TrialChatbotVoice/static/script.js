document.addEventListener('DOMContentLoaded', () => {
  const messageInput = document.getElementById('messageInput');
  const sendButton = document.getElementById('sendButton');
  const micButton = document.getElementById('micButton');
  const chatBody = document.querySelector('.chat-body');
  const typingIndicator = document.querySelector('.typing-indicator');

  const history = [];
  let recorder = null;
  let busy = false;

  function addMessage(text, className, sources = []) {
    const element = document.createElement('div');
    element.className = `message ${className}`;
    element.textContent = text;
    if (sources.length) {
      const note = document.createElement('div');
      note.className = 'sources';
      note.textContent = `Sources: ${sources.join(', ')}`;
      element.appendChild(note);
    }
    chatBody.insertBefore(element, typingIndicator);
    chatBody.scrollTop = chatBody.scrollHeight;
  }

  function setBusy(value) {
    busy = value;
    typingIndicator.hidden = !value;
    sendButton.disabled = value;
    micButton.disabled = value;
    chatBody.scrollTop = chatBody.scrollHeight;
  }

  async function post(url, options) {
    const response = await fetch(url, { method: 'POST', ...options });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
    return data;
  }

  async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || busy) return;
    messageInput.value = '';
    addMessage(message, 'user');
    setBusy(true);
    try {
      const data = await post('/process-message', {
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, history: history.slice(-6) }),
      });
      addMessage(data.response, 'bot', data.sources);
      history.push({ role: 'user', content: message }, { role: 'assistant', content: data.response });
    } catch (error) {
      addMessage(error.message, 'error');
    } finally {
      setBusy(false);
      messageInput.focus();
    }
  }

  async function transcribe(blob) {
    setBusy(true);
    try {
      const body = new FormData();
      body.append('audio', blob, 'recording');
      const { text } = await post('/transcribe', { body });
      if (text) messageInput.value = text; // let the user check it before sending
      else addMessage("I couldn't hear anything. Please try again.", 'error');
    } catch (error) {
      addMessage(error.message, 'error');
    } finally {
      setBusy(false);
      messageInput.focus();
    }
  }

  async function toggleRecording() {
    if (recorder) {
      recorder.stop();
      return;
    }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      addMessage('Please allow microphone access to use voice input.', 'error');
      return;
    }
    const chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (event) => chunks.push(event.data);
    recorder.onstop = () => {
      const type = recorder.mimeType;
      stream.getTracks().forEach((track) => track.stop());
      recorder = null;
      micButton.textContent = '🎤';
      transcribe(new Blob(chunks, { type }));
    };
    recorder.start();
    micButton.textContent = '🔴';
  }

  sendButton.addEventListener('click', sendMessage);
  micButton.addEventListener('click', toggleRecording);
  messageInput.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.isComposing) sendMessage();
  });

  addMessage('Hi! How can I help you?', 'bot');
});
