/**
 * The parts of the controller as the app shows them: name, measurement keys and test command per part.
 * Used by Onderdelen (`DeviceComponentsCard`) and the Debug tab (`DebugPanel`), which also uses `tagMessages`
 * to find out which raw MQTT messages belong to which part.
 */
import { COMPONENT_IDS, type ComponentId, type Measurement, type RawMessage } from '@/types/device'

export type TestCommand = 'test_led_ring' | 'test_speaker' | 'test_gps'

export interface PartValue {
  key: string
  format: (value: Measurement) => string
}

export interface Part {
  label: string
  values: PartValue[]
  test?: TestCommand
  /** Words in a log line that point to this part (lower case). */
  keywords: string[]
}

const number = (digits: number, unit: string) => (value: Measurement) =>
  typeof value === 'number'
    ? `${value.toLocaleString('nl-NL', { maximumFractionDigits: digits, minimumFractionDigits: digits })} ${unit}`.trim()
    : String(value)

export const PARTS: Record<ComponentId, Part> = {
  imu: {
    label: 'Beweging',
    values: [
      { key: 'steps', format: number(0, 'stappen') },
      { key: 'accel_g', format: number(2, 'g') },
    ],
    keywords: ['imu', 'lsm6', 'stappen', 'beweging'],
  },
  compass: {
    label: 'Kompas',
    values: [{ key: 'heading_deg', format: number(0, '°') }],
    keywords: ['kompas', 'lis3mdl'],
  },
  climate: {
    label: 'Temperatuur en vocht',
    values: [
      { key: 'temp_c', format: number(1, '°C') },
      { key: 'humidity', format: number(0, '%') },
    ],
    keywords: ['sht4', 'klimaat', 'temperatuur', 'vocht'],
  },
  gps: {
    label: 'GPS',
    values: [{ key: 'gps_sats', format: number(0, 'satellieten') }],
    test: 'test_gps',
    keywords: ['gps', 'gnss', 'satelliet', 'l76k'],
  },
  battery: {
    label: 'Batterij',
    values: [
      { key: 'battery_pct', format: number(0, '%') },
      { key: 'battery_v', format: number(2, 'V') },
    ],
    keywords: ['batterij', 'max17048', 'accu'],
  },
  camera: { label: 'Camera', values: [], keywords: ['camera', 'sccb'] },
  storage: { label: 'microSD', values: [], keywords: ['sd-kaart', 'microsd', 'sd kaart', ' sd '] },
  microphone: {
    label: 'Microfoon',
    values: [{ key: 'mic_db', format: number(0, 'dB') }],
    keywords: ['microfoon', 'mic', 'pdm'],
  },
  speaker: { label: 'Speaker', values: [], test: 'test_speaker', keywords: ['speaker', 'luidspreker', 'max98357'] },
  led_ring: { label: 'Led-ring', values: [], test: 'test_led_ring', keywords: ['led-ring', 'ledring', 'led ring'] },
  keypad: {
    label: 'Keypad',
    values: [
      { key: 'keypad_key', format: (v) => (v === 0 ? 'geen toets' : `toets ${String(v)}`) },
      { key: 'keypad_mv', format: number(0, 'mV') },
    ],
    keywords: ['keypad', 'toets'],
  },
  // Telemetry sends a boolean, the live stream 0/1
  button: {
    label: 'Duimknop',
    values: [{ key: 'button_pressed', format: (v) => (v ? 'ingedrukt' : 'los') }],
    keywords: ['duimknop', 'knop'],
  },
}

const PART_OF_KEY = new Map<string, ComponentId>(
  COMPONENT_IDS.flatMap((id) => PARTS[id].values.map((v) => [v.key, id] as [string, ComponentId])),
)
const PART_OF_COMMAND = new Map<string, ComponentId>(
  COMPONENT_IDS.flatMap((id) => {
    const test = PARTS[id].test
    return test ? [[test, id] as [string, ComponentId]] : []
  }),
)

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isComponentId(value: unknown): value is ComponentId {
  return typeof value === 'string' && (COMPONENT_IDS as readonly string[]).includes(value)
}

/** The parts whose measurement keys are in a telemetry or live message. */
export function partsOfData(data: unknown): ComponentId[] {
  if (!isRecord(data)) return []
  return [...new Set(Object.keys(data).flatMap((key) => PART_OF_KEY.get(key) ?? []))]
}

/** The part a log line is about: the `component` field if the firmware sends it, otherwise words in the text. */
export function partsOfLog(parsed: Record<string, unknown>): ComponentId[] {
  if (isComponentId(parsed.component)) return [parsed.component]
  const text = ` ${String(parsed.msg ?? '').toLowerCase()} `
  return COMPONENT_IDS.filter((id) => PARTS[id].keywords.some((word) => text.includes(word)))
}

/**
 * Which parts every message is about, by `seq`. Expects the messages oldest first: an ack belongs to the part of
 * its command, and a components message only to the parts whose state or detail changed since the one before.
 */
export function tagMessages(messages: RawMessage[]): Map<number, ComponentId[]> {
  const tags = new Map<number, ComponentId[]>()
  const commandParts = new Map<string, ComponentId[]>()
  let previous: Record<string, unknown> | null = null

  for (const message of messages) {
    const parsed = isRecord(message.parsed) ? message.parsed : {}
    let parts: ComponentId[] = []
    switch (message.kind) {
      case 'telemetry':
      case 'live':
        parts = partsOfData(parsed.data)
        break
      case 'log':
        parts = partsOfLog(parsed)
        break
      case 'cmd': {
        const args = isRecord(parsed.args) ? parsed.args : {}
        const byName = PART_OF_COMMAND.get(String(parsed.name))
        parts = isComponentId(args.component) ? [args.component] : byName ? [byName] : []
        if (typeof parsed.id === 'string') commandParts.set(parsed.id, parts)
        break
      }
      case 'ack':
        parts = commandParts.get(String(parsed.id)) ?? []
        break
      case 'components': {
        const current = isRecord(parsed.components) ? parsed.components : {}
        const before = previous
        parts = COMPONENT_IDS.filter(
          (id) => id in current && JSON.stringify(current[id]) !== JSON.stringify(before?.[id]),
        )
        if (message.valid) previous = current
        break
      }
      default:
        if (isComponentId(parsed.component)) parts = [parsed.component]
    }
    tags.set(message.seq, parts)
  }
  return tags
}

/** One line about a message for the timeline; `only` limits telemetry and live to the keys of one part. */
export function summarize(message: RawMessage, only?: ComponentId): string {
  if (!isRecord(message.parsed)) return message.raw.slice(0, 160)
  const p = message.parsed
  switch (message.kind) {
    case 'telemetry':
    case 'live': {
      const data = isRecord(p.data) ? p.data : {}
      const keys = only ? PARTS[only].values.map((v) => v.key).filter((k) => k in data) : Object.keys(data)
      return keys.map((key) => `${key}=${JSON.stringify(data[key])}`).join('  ')
    }
    case 'log':
      return `${String(p.level ?? '').toUpperCase()} ${String(p.msg ?? '')}`
    case 'cmd': {
      const args = isRecord(p.args) && Object.keys(p.args).length ? ` ${JSON.stringify(p.args)}` : ''
      return `${String(p.name)}${args}`
    }
    case 'ack':
      return p.ok ? 'uitgevoerd' : `geweigerd: ${String(p.error ?? 'onbekende fout')}`
    case 'components': {
      const components = isRecord(p.components) ? p.components : {}
      const ids = only ? [only] : Object.keys(components)
      return ids
        .filter((id) => isRecord(components[id]))
        .map((id) => {
          const c = components[id] as Record<string, unknown>
          return `${id}: ${String(c.state)}${c.detail ? ` (${String(c.detail)})` : ''}`
        })
        .join('  ·  ')
    }
    case 'diag': {
      const data = isRecord(p.data) ? p.data : {}
      const lines = Array.isArray(data.nmea) ? ` · ${data.nmea.length} NMEA-zinnen` : ''
      const values = Object.entries(data)
        .filter(([, value]) => !Array.isArray(value))
        .slice(0, 6)
        .map(([key, value]) => `${key}=${JSON.stringify(value)}`)
        .join('  ')
      return `${String(p.component)}: ${values}${lines}`
    }
    case 'status':
      return String(p.state)
    case 'info':
      return `firmware ${String(p.firmware)} · ${String(p.board)}${p.ip ? ` · ${String(p.ip)}` : ''}`
    default:
      return message.raw.slice(0, 160)
  }
}
