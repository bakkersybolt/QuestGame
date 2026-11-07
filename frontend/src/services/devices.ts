import { api } from '@/services/api'
import type {
  CompassMode,
  CompassUpdate,
  Contract,
  Device,
  DeviceCommand,
  DeviceCreated,
  DeviceCredentials,
  LoginCodeUpdate,
  RawMessage,
  TelemetryPoint,
} from '@/types/device'

/** Calls of `/api/v1/devices` and `/api/v1/contract` (see `backend/app/api/v1/endpoints/devices.py`). */

export async function listDevices(): Promise<Device[]> {
  return (await api.get<Device[]>('/devices')).data
}

export async function getDevice(deviceId: string): Promise<Device> {
  return (await api.get<Device>(`/devices/${deviceId}`)).data
}

export async function createDevice(name: string): Promise<DeviceCreated> {
  return (await api.post<DeviceCreated>('/devices', { name })).data
}

export async function deleteDevice(deviceId: string): Promise<void> {
  await api.delete(`/devices/${deviceId}`)
}

export async function rotateCredentials(deviceId: string): Promise<DeviceCredentials> {
  return (await api.post<DeviceCredentials>(`/devices/${deviceId}/credentials`)).data
}

/** Sets, changes or (with `null`) clears the code of 4 digits (409 when another device has it). */
export async function setLoginCode(deviceId: string, loginCode: string | null): Promise<Device> {
  const body: LoginCodeUpdate = { login_code: loginCode }
  return (await api.put<Device>(`/devices/${deviceId}/login-code`, body)).data
}

/** Unlinks the communicator from the player; its head goes back to `unlinked` (204, also when not linked). */
export async function unlinkDevice(deviceId: string): Promise<void> {
  await api.post(`/devices/${deviceId}/unlink`)
}

/** Sets the stand of the compass (off / north / quest); the backend publishes it to the device (retained). */
export async function setCompass(deviceId: string, mode: CompassMode): Promise<Device> {
  const body: CompassUpdate = { mode }
  return (await api.put<Device>(`/devices/${deviceId}/compass`, body)).data
}

export async function listTelemetry(deviceId: string, limit = 20): Promise<TelemetryPoint[]> {
  return (await api.get<TelemetryPoint[]>(`/devices/${deviceId}/telemetry`, { params: { limit } })).data
}

/** The last raw MQTT messages to and from the device, newest first (in memory in the backend). */
export async function listMessages(deviceId: string, limit = 500): Promise<RawMessage[]> {
  return (await api.get<RawMessage[]>(`/devices/${deviceId}/messages`, { params: { limit } })).data
}

export async function listCommands(deviceId: string): Promise<DeviceCommand[]> {
  return (await api.get<DeviceCommand[]>(`/devices/${deviceId}/commands`)).data
}

export async function sendCommand(
  deviceId: string,
  name: string,
  args: Record<string, unknown>,
): Promise<DeviceCommand> {
  return (await api.post<DeviceCommand>(`/devices/${deviceId}/commands`, { name, args })).data
}

export async function getContract(): Promise<Contract> {
  return (await api.get<Contract>('/contract')).data
}
