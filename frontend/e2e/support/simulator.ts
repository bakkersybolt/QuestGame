import { type ChildProcess, spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'

import { E2E_PASSWORD } from './mocks'

/**
 * The device simulator (`tools/simulate_device.py`) as a subprocess against the e2e backend. It creates its device
 * through the API (logged in with `APP_PASSWORD`) and talks to the local Mosquitto from the root `.env`
 * (`docker compose up -d mosquitto`). `clearSimulator` removes its retained status and info from the broker again.
 */
const ROOT = fileURLToPath(new URL('../../../', import.meta.url))
const PYTHON = `${ROOT}backend/.venv/bin/python`
const SCRIPT = `${ROOT}tools/simulate_device.py`
const API = `http://localhost:${Number(process.env.E2E_BACKEND_PORT) || 8210}/api/v1`

export interface Simulator {
  /** Everything the simulator printed, for the error message when the device does not come online. */
  output: () => string
  stop: () => Promise<void>
}

function args(deviceId: string, extra: string[]): string[] {
  return [SCRIPT, '--device-id', deviceId, '--api', API, ...extra]
}

const running = new Set<ChildProcess>()
// A crashed test run must not leave a simulator behind
process.on('exit', () => running.forEach((child) => child.kill('SIGKILL')))

export function startSimulator(deviceId: string, extra: string[] = []): Simulator {
  const child = spawn(PYTHON, args(deviceId, ['--interval', '60', ...extra]), {
    cwd: ROOT,
    env: { ...process.env, APP_PASSWORD: E2E_PASSWORD, PYTHONUNBUFFERED: '1' },
  })
  running.add(child)
  let output = ''
  child.stdout.on('data', (chunk: Buffer) => (output += chunk.toString()))
  child.stderr.on('data', (chunk: Buffer) => (output += chunk.toString()))
  return {
    output: () => output,
    stop: () =>
      new Promise((resolve) => {
        if (child.exitCode !== null) return resolve()
        child.once('exit', () => {
          running.delete(child)
          resolve()
        })
        child.kill('SIGINT') // like Ctrl+C: the simulator says offline before it leaves
      }),
  }
}

/** Removes the retained status and info of the device from the broker (before deleting it). */
export function clearSimulator(deviceId: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const child = spawn(PYTHON, args(deviceId, ['--clear-retained']), {
      cwd: ROOT,
      env: { ...process.env, APP_PASSWORD: E2E_PASSWORD },
    })
    let output = ''
    child.stderr.on('data', (chunk: Buffer) => (output += chunk.toString()))
    child.on('exit', (code) => (code === 0 ? resolve() : reject(new Error(`--clear-retained mislukt: ${output}`))))
  })
}
