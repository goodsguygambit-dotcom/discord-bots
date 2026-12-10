
import 'dotenv/config';
import { spawn } from 'node:child_process';
import path from 'node:path';

const root = process.cwd();
const python = process.env.PYTHON_BIN || 'python3';

const jobs = [
  {
    name: 'MENU BOT',
    command: python,
    args: [path.join(root, 'bot.cpython-311.pyc')],
    token: process.env.MENU_BOT_TOKEN,
  },
  {
    name: 'SLIP BOT',
    command: process.execPath,
    args: [path.join(root, 'index.js')],
    token: process.env.SLIP_BOT_TOKEN,
  },
];

if (!process.env.MENU_BOT_TOKEN) {
  throw new Error('Missing MENU_BOT_TOKEN');
}

if (!process.env.SLIP_BOT_TOKEN) {
  throw new Error('Missing SLIP_BOT_TOKEN');
}

const children = new Set();
let stopping = false;

function start(job) {
  const child = spawn(job.command, job.args, {
    cwd: root,
    stdio: 'inherit',
    env: {
      ...process.env,
      DISCORD_TOKEN: job.token,
      PYTHON_DOTENV_DISABLED: '1',
    },
  });

  children.add(child);

  console.log(
    `[${job.name}] started (pid ${child.pid ?? 'unknown'})`
  );

  child.on('error', error => {
    console.error(`[${job.name}] failed to start:`, error);
  });

  child.on('exit', (code, signal) => {
    children.delete(child);

    if (stopping) return;

    console.error(
      `[${job.name}] exited (code=${code}, signal=${signal}). Restarting in 5 seconds...`
    );

    setTimeout(() => {
      if (!stopping) start(job);
    }, 5000);
  });
}

for (const job of jobs) {
  start(job);
}

function shutdown(signal) {
  if (stopping) return;

  stopping = true;

  console.log(`Received ${signal}; stopping both bots...`);

  for (const child of children) {
    child.kill(signal);
  }

  setTimeout(() => process.exit(0), 5000).unref();
}

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));
