import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

/**
 * E2E runs start their own backend and frontend on dedicated ports with a
 * dedicated, freshly seeded SQLite database. Ports default to values derived
 * from this checkout's path, so separate worktrees do not collide; override
 * them with E2E_BACKEND_PORT / E2E_FRONTEND_PORT.
 */
const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repositoryDir = path.resolve(frontendDir, '..');
// Pick up E2E_* settings from the worktree's .env without overriding real environment variables.
const envFile = path.join(repositoryDir, '.env');
if (existsSync(envFile)) {
  for (const line of readFileSync(envFile, 'utf8').split(/\r?\n/)) {
    const match = /^\s*(E2E_[A-Z_]+|PYTHON)\s*=\s*(.*?)\s*$/.exec(line);
    if (match && process.env[match[1]!] === undefined) process.env[match[1]!] = match[2];
  }
}

const pathHash = createHash('sha256').update(repositoryDir).digest().readUInt16BE(0);
const derivedOffset = pathHash % 1000;

export const e2eEnvironment = {
  frontendDir,
  backendDir: path.join(repositoryDir, 'backend'),
  python: process.env.PYTHON ?? path.join(repositoryDir, 'backend', '.venv', 'bin', 'python'),
  backendPort: Number(process.env.E2E_BACKEND_PORT ?? 18000 + derivedOffset),
  frontendPort: Number(process.env.E2E_FRONTEND_PORT ?? 15000 + derivedOffset),
  databasePath: process.env.E2E_DATABASE_PATH ?? 'data/e2e.sqlite3',
};

export const backendUrl = `http://127.0.0.1:${e2eEnvironment.backendPort}`;
export const frontendUrl = `http://127.0.0.1:${e2eEnvironment.frontendPort}`;
