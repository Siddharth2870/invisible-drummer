/**
 * app.js
 * Handles:
 *  - WebSocket connection to FastAPI /ws
 *  - Webcam stream displayed in <video>
 *  - Canvas overlay for landmark skeleton
 *  - Pad flash on drum trigger
 *  - Beat history visualizer
 *  - Stats: BPM estimate, hit count, latency
 */

// ── MediaPipe landmark connections (hand skeleton) ──────────────────────────
const HAND_CONNECTIONS = [
  [0,1],[1,2],[2,3],[3,4],       // thumb
  [0,5],[5,6],[6,7],[7,8],       // index
  [0,9],[9,10],[10,11],[11,12],  // middle
  [0,13],[13,14],[14,15],[15,16],// ring
  [0,17],[17,18],[18,19],[19,20],// pinky
  [5,9],[9,13],[13,17],          // palm
];

const FINGER_COLORS = {
  4:  '#e8ff00', // thumb  → clap
  8:  '#00e5ff', // index  → hihat
  12: '#ff3c00', // middle → snare
  16: '#ff00aa', // ring   → kick
  20: '#aa00ff', // pinky  → tom
};

const DRUM_COLORS = {
  hihat: '#00e5ff',
  snare: '#ff3c00',
  kick:  '#ff00aa',
  tom:   '#aa00ff',
  clap:  '#e8ff00',
};

// ── DOM refs ─────────────────────────────────────────────────────────────────
const video      = document.getElementById('video');
const overlay    = document.getElementById('overlay');
const ctx        = overlay.getContext('2d');
const statusDot  = document.getElementById('statusDot');
const statusLabel= document.getElementById('statusLabel');
const handStatus = document.getElementById('handStatus');
const beatTrack  = document.getElementById('beatTrack');
const statBPM    = document.getElementById('statBPM');
const statHits   = document.getElementById('statHits');
const statLatency= document.getElementById('statLatency');
const fpsCtr     = document.getElementById('fps');

// ── State ─────────────────────────────────────────────────────────────────────
let totalHits = 0;
let hitTimes  = [];          // timestamps of recent hits for BPM calc
let lastFrameTime = performance.now();
let frameCount = 0;
let wsSendTime = 0;

// ── Webcam ────────────────────────────────────────────────────────────────────
async function startCamera() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: 'user' },
      audio: false,
    });
    video.srcObject = stream;
  } catch (e) {
    handStatus.textContent = 'CAMERA ACCESS DENIED';
    console.error('[camera]', e);
  }
}

// ── WebSocket ─────────────────────────────────────────────────────────────────
function connectWS() {
  const ws = new WebSocket(`ws://${location.host}/ws`);

  ws.onopen = () => {
    statusDot.className  = 'status-dot connected';
    statusLabel.textContent = 'LIVE';
    // ping for latency
    wsSendTime = performance.now();
    ws.send('ping');
  };

  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);

    if (msg.type === 'trigger') {
      handleTrigger(msg.drum);
    } else if (msg.type === 'landmarks') {
      renderLandmarks(msg.data, msg.frame);
      // latency approximation via round-trip
      const lat = Math.round(performance.now() - wsSendTime);
      statLatency.textContent = lat;
      wsSendTime = performance.now();
      ws.send('ping');
    }

    // FPS counter
    frameCount++;
    const now = performance.now();
    if (now - lastFrameTime >= 1000) {
      fpsCtr.textContent = `${frameCount} FPS`;
      frameCount = 0;
      lastFrameTime = now;
    }
  };

  ws.onclose = () => {
    statusDot.className  = 'status-dot error';
    statusLabel.textContent = 'DISCONNECTED';
    setTimeout(connectWS, 2000);
  };

  ws.onerror = () => {
    statusDot.className  = 'status-dot error';
    statusLabel.textContent = 'ERROR';
  };
}

// ── Drum trigger handling ─────────────────────────────────────────────────────
function handleTrigger(drum) {
  // Flash pad
  const pad = document.getElementById(`pad-${drum}`);
  if (pad) {
    pad.classList.add('hit');
    setTimeout(() => pad.classList.remove('hit'), 120);
  }

  // Stats
  totalHits++;
  statHits.textContent = totalHits;

  const now = Date.now();
  hitTimes.push(now);
  hitTimes = hitTimes.filter(t => now - t < 5000); // last 5s
  if (hitTimes.length >= 2) {
    const intervals = hitTimes.slice(1).map((t, i) => t - hitTimes[i]);
    const avgInterval = intervals.reduce((a, b) => a + b, 0) / intervals.length;
    const bpm = Math.round(60000 / avgInterval);
    statBPM.textContent = bpm > 300 ? '—' : bpm;
  }

  // Beat history bar
  addBeatBar(drum);
}

function addBeatBar(drum) {
  const bar = document.createElement('div');
  bar.className = 'beat-bar';
  const height = 12 + Math.random() * 32;
  bar.style.height = `${height}px`;
  bar.style.background = DRUM_COLORS[drum] || '#e8ff00';
  beatTrack.appendChild(bar);

  // Keep last ~60 bars
  while (beatTrack.children.length > 60) {
    beatTrack.removeChild(beatTrack.firstChild);
  }
}

// ── Landmark rendering ────────────────────────────────────────────────────────
function renderLandmarks(landmarks, frame) {
  // Resize canvas to match video display size
  const rect = video.getBoundingClientRect();
  overlay.width  = rect.width;
  overlay.height = rect.height;

  ctx.clearRect(0, 0, overlay.width, overlay.height);

  if (!landmarks || landmarks.length === 0) {
    handStatus.textContent = 'NO HAND DETECTED';
    handStatus.className = 'hand-status';
    return;
  }

  handStatus.textContent = 'HAND DETECTED';
  handStatus.className = 'hand-status detected';

  const lmMap = {};
  for (const lm of landmarks) lmMap[lm.index] = lm;

  const W = overlay.width;
  const H = overlay.height;

  const px = (lm) => ({
    x: (1 - lm.x) * W,  // mirror x to match mirrored video
    y: lm.y * H,
  });

  // Draw connections
  ctx.lineWidth = 1.5;
  ctx.strokeStyle = 'rgba(255,255,255,0.15)';
  for (const [a, b] of HAND_CONNECTIONS) {
    if (!lmMap[a] || !lmMap[b]) continue;
    const pa = px(lmMap[a]);
    const pb = px(lmMap[b]);
    ctx.beginPath();
    ctx.moveTo(pa.x, pa.y);
    ctx.lineTo(pb.x, pb.y);
    ctx.stroke();
  }

  // Draw landmark dots
  for (const lm of landmarks) {
    const p = px(lm);
    const color = FINGER_COLORS[lm.index] || 'rgba(255,255,255,0.4)';
    const radius = FINGER_COLORS[lm.index] ? 5 : 2.5;

    ctx.beginPath();
    ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();

    if (FINGER_COLORS[lm.index]) {
      ctx.beginPath();
      ctx.arc(p.x, p.y, radius + 3, 0, Math.PI * 2);
      ctx.strokeStyle = color;
      ctx.globalAlpha = 0.35;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.globalAlpha = 1;
    }
  }
}

// ── Init ──────────────────────────────────────────────────────────────────────
startCamera();
connectWS();
