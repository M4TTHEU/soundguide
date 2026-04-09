const { app, BrowserWindow, shell, globalShortcut, ipcMain, dialog } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const http = require('http');
const fs = require('fs');

const FLASK_PORT = 5050;
const FLASK_URL = `http://localhost:${FLASK_PORT}`;

let mainWindow = null;
let flaskProcess = null;

// ─── Find Python executable ───────────────────────────────────────────────────
function getPythonPath() {
  const base = app.isPackaged ? process.resourcesPath : __dirname;
  const isMac = process.platform === 'darwin';

  const candidates = isMac ? [
    // Mac: venv inside project
    path.join(base, 'python', 'venv', 'bin', 'python3'),
    path.join(__dirname, 'python', 'venv', 'bin', 'python3'),
  ] : [
    // Windows: embedded Python first, then venv
    path.join(base, 'python-embed', 'python.exe'),
    path.join(__dirname, 'python-embed', 'python.exe'),
    path.join(__dirname, 'python', 'venv', 'Scripts', 'python.exe'),
  ];

  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }

  // System fallback
  return isMac ? 'python3' : 'py';
}

function getFlaskCwd() {
  const base = app.isPackaged ? process.resourcesPath : __dirname;
  const packed = path.join(base, 'python');
  if (fs.existsSync(packed)) return packed;
  return path.join(__dirname, 'python');
}

// ─── Start Flask ──────────────────────────────────────────────────────────────
function startFlask() {
  const python = getPythonPath();
  const cwd    = getFlaskCwd();
  const script = path.join(cwd, 'app.py');

  // Use -c so we can inject sys.path before importing app modules
  // (embedded Python ignores PYTHONPATH when a ._pth file is present)
  const runCmd = `import sys, os; sys.path.insert(0, os.getcwd()); exec(open('app.py').read())`;
  flaskProcess = spawn(python, ['-c', runCmd], {
    cwd,
    env: { ...process.env, PYTHONUNBUFFERED: '1' },
    windowsHide: process.platform === 'win32',
  });

  flaskProcess.stdout.on('data', (d) => console.log('[Flask]', d.toString().trim()));
  flaskProcess.stderr.on('data', (d) => console.error('[Flask]', d.toString().trim()));
  flaskProcess.on('exit', (code) => console.log(`[Flask] exited with code ${code}`));
}

// ─── Poll until Flask is ready ────────────────────────────────────────────────
function waitForFlask(retries = 40, delay = 500) {
  return new Promise((resolve, reject) => {
    const attempt = (n) => {
      http.get(FLASK_URL, (res) => {
        if (res.statusCode < 500) resolve();
        else if (n > 0) setTimeout(() => attempt(n - 1), delay);
        else reject(new Error('Flask did not start in time'));
      }).on('error', () => {
        if (n > 0) setTimeout(() => attempt(n - 1), delay);
        else reject(new Error('Flask did not start in time'));
      });
    };
    attempt(retries);
  });
}

// ─── Loading screen HTML ──────────────────────────────────────────────────────
function loadingHTML() {
  return `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: #070707;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100vh;
    font-family: 'Courier New', monospace;
    color: #fff;
    -webkit-app-region: drag;
  }
  .title {
    font-size: 28px;
    font-weight: 700;
    letter-spacing: 4px;
    background: linear-gradient(135deg, #A91B60 0%, #7B2D8E 50%, #3D3D91 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 6px;
  }
  .sub {
    font-size: 9px;
    letter-spacing: 2px;
    color: #555;
    margin-bottom: 40px;
  }
  .bar {
    width: 180px;
    height: 2px;
    background: #1a1a1a;
    border-radius: 1px;
    overflow: hidden;
  }
  .fill {
    height: 100%;
    background: linear-gradient(90deg, #A91B60, #7B2D8E);
    animation: load 1.6s ease-in-out infinite;
    border-radius: 1px;
  }
  @keyframes load {
    0%   { width: 0%; margin-left: 0; }
    50%  { width: 60%; margin-left: 20%; }
    100% { width: 0%; margin-left: 100%; }
  }
  .status {
    margin-top: 16px;
    font-size: 8px;
    letter-spacing: 1.5px;
    color: #444;
  }
</style>
</head>
<body>
  <div class="title">STORYTELLER</div>
  <div class="sub">BY UNPREDICTABLE SOUND</div>
  <div class="bar"><div class="fill"></div></div>
  <div class="status">STARTING ENGINE...</div>
</body>
</html>`;
}

// ─── Create main window ───────────────────────────────────────────────────────
function createWindow() {
  const isMac = process.platform === 'darwin';

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    backgroundColor: '#070707',
    // Native frame on all platforms — gives OS close/min/max buttons
    // and fixes input focus issues on Windows with frameless mode
    frame: true,
    titleBarStyle: isMac ? 'hiddenInset' : 'default',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    show: false,
  });

  // Load the branded loading screen first
  mainWindow.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(loadingHTML())}`);
  mainWindow.once('ready-to-show', () => mainWindow.show());

  // Open external links in system browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: 'deny' };
  });

  // Ctrl+Shift+I / F12 → open devtools
  mainWindow.webContents.on('before-input-event', (_, input) => {
    if ((input.control && input.shift && input.key === 'I') || input.key === 'F12') {
      mainWindow.webContents.openDevTools();
    }
  });

  mainWindow.on('closed', () => { mainWindow = null; });
}

// ─── App lifecycle ────────────────────────────────────────────────────────────
// ─── IPC: native folder picker ────────────────────────────────────────────────
ipcMain.handle('select-folder', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openDirectory'],
    title: 'Select Music Folder',
  });
  if (result.canceled) return null;
  return result.filePaths[0];
});

app.whenReady().then(async () => {
  createWindow();
  startFlask();

  try {
    await waitForFlask();
    if (mainWindow) {
      mainWindow.loadURL(FLASK_URL);
      mainWindow.once('did-finish-load', () => mainWindow.focus());
    }
  } catch (err) {
    console.error(err.message);
    if (mainWindow) {
      mainWindow.loadURL(`data:text/html,<body style="background:#070707;color:#A91B60;font-family:monospace;display:flex;align-items:center;justify-content:center;height:100vh;"><div>Failed to start Flask server.<br>Check console for details.</div></body>`);
    }
  }
});

app.on('window-all-closed', () => {
  if (flaskProcess) {
    flaskProcess.kill();
    flaskProcess = null;
  }
  app.quit();
});

app.on('before-quit', () => {
  if (flaskProcess) {
    flaskProcess.kill();
    flaskProcess = null;
  }
});
