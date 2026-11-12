import { api } from '@/services/api'
import type { TestModeStatus, TestOutingCreate, TestScenario } from '@/types/testMode'

/** Calls of `/api/v1/test-mode` (see `backend/app/api/v1/endpoints/test_mode.py`); only with DEBUG on. */

export async function getTestStatus(): Promise<TestModeStatus> {
  return (await api.get<TestModeStatus>('/test-mode')).data
}

export async function getTestScenarios(): Promise<TestScenario[]> {
  return (await api.get<TestScenario[]>('/test-mode/scenarios')).data
}

/** Creates the test communicator (or reuses it), gives it a code and switches it on. */
export async function prepareTestDevice(): Promise<TestModeStatus> {
  return (await api.post<TestModeStatus>('/test-mode/device')).data
}

/** Links it to the player, like the first login with its code. */
export async function linkTestDevice(): Promise<TestModeStatus> {
  return (await api.post<TestModeStatus>('/test-mode/link')).data
}

export async function connectTestDevice(): Promise<TestModeStatus> {
  return (await api.post<TestModeStatus>('/test-mode/connect')).data
}

export async function disconnectTestDevice(): Promise<TestModeStatus> {
  return (await api.post<TestModeStatus>('/test-mode/disconnect')).data
}

export async function setTestSpeed(speed: number): Promise<TestModeStatus> {
  return (await api.put<TestModeStatus>('/test-mode/speed', { speed })).data
}

export async function playTestOuting(body: TestOutingCreate): Promise<TestModeStatus> {
  return (await api.post<TestModeStatus>('/test-mode/outing', body)).data
}

export async function playTestScenario(name: string, step: number | null = null): Promise<TestModeStatus> {
  return (await api.post<TestModeStatus>('/test-mode/scenario', { name, step })).data
}

export async function clearTestLog(): Promise<TestModeStatus> {
  return (await api.delete<TestModeStatus>('/test-mode/log')).data
}
