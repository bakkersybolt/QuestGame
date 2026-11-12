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

export interface ScenarioRun {
  /** A scenario of `tools/sim_scenarios.py` (`--scenario`); leave out to only send what `logStore` still holds. */
  scenario?: string
  /** One step of the scenario (`--step`, 1-based). */
  step?: number
  /** Stop after this many published chunks (`--drop-after`): a connection that drops halfway. */
  dropAfter?: number
  /** The file with the unacknowledged chunks (`--log-store`), so a next run continues where this one stopped. */
  logStore: string
  /** Throw away what `logStore` still holds first (`--clear-log`). */
  clearLog?: boolean
}

/**
 * Plays a scenario of the continuous log at once (`--speed 0`) and waits until the simulator exits: with
 * `--exit-when-done` when every chunk is acknowledged, or after `dropAfter` chunks. Resolves with its output.
 */
export function runScenario(deviceId: string, run: ScenarioRun, timeout = 60_000): Promise<string> {
  const extra = ['--interval', '60', '--speed', '0', '--exit-when-done', '--log-store', run.logStore]
  if (run.scenario) extra.push('--scenario', run.scenario)
  if (run.step !== undefined) extra.push('--step', String(run.step))
  if (run.dropAfter !== undefined) extra.push('--drop-after', String(run.dropAfter))
  if (run.clearLog) extra.push('--clear-log')
  return new Promise((resolve, reject) => {
    const child = spawn(PYTHON, args(deviceId, extra), {
      cwd: ROOT,
      env: { ...process.env, APP_PASSWORD: E2E_PASSWORD, PYTHONUNBUFFERED: '1' },
    })
    running.add(child)
    let output = ''
    child.stdout.on('data', (chunk: Buffer) => (output += chunk.toString()))
    child.stderr.on('data', (chunk: Buffer) => (output += chunk.toString()))
    const timer = setTimeout(() => child.kill('SIGKILL'), timeout)
    child.on('exit', (code) => {
      clearTimeout(timer)
      running.delete(child)
      if (code === 0) resolve(output)
      else reject(new Error(`simulator --scenario ${run.scenario ?? '(log)'} stopte met ${code}:\n${output}`))
    })
  })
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
