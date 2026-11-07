import { api } from '@/services/api'
import type {
  Contract,
  Device,
  DeviceCommand,
  DeviceCreated,
  DeviceCredentials,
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
