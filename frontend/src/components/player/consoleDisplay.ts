/**
 * Display rules of the player screens (#2 Controlescherm, #11 Kaart), shared by the views and the SVG components
 * (bouwplan sprint 5, "Gedeelde weergaveregels"): energy as a whole number, the meter as `ceil(energy / 10)` of 10
 * blocks, ▒ for what did not come through of a message (deterministic on the message id), and the Dutch labels.
 */
import type { ConsoleDevice, Console, GuardianElement, MeterKey, PlayerMessage } from '@/types'

/** Number of blocks of the energy meter on #2. */
export const ENERGY_BLOCKS = 10

/** Energy below this: the guardians cannot be reached yet (first contact at 35%, `06-schermen.md`). */
export const FIRST_CONTACT_ENERGY = 35
/** Energy below this: the connection is weak (Besluit "Meters bij de start": `connection` = `weak` below 50). */
export const WEAK_CONNECTION_ENERGY = 50

/** Communication energy as a whole number 0–100. */
export function energyPercent(energy: number): number {
  return Math.min(100, Math.max(0, Math.round(energy)))
}

/** How many of the 10 blocks are lit: `ceil(energy / 10)`, so 5% lights one block. */
export function energyBlocks(energy: number): number {
  return Math.min(ENERGY_BLOCKS, Math.ceil(energyPercent(energy) / 10))
}

/** The pill in the top bar of #2. */
export type ConnectionLevel = 'none' | 'weak' | 'good'

/**
 * "Geen netwerk" while the communicator is offline or the energy is below the first contact, "Verbinding zwak"
 * below 50%, else "Verbonden" (as in the mockups: 5% → "Geen netwerk", 35% → "Verbinding zwak").
 */
export function connectionLevel(energy: number, device: Pick<ConsoleDevice, 'online'>): ConnectionLevel {
  if (!device.online || energy < FIRST_CONTACT_ENERGY) return 'none'
  if (energy < WEAK_CONNECTION_ENERGY) return 'weak'
  return 'good'
}

export const CONNECTION_LABELS: Readonly<Record<ConnectionLevel, string>> = {
  none: 'Geen netwerk',
  weak: 'Verbinding zwak',
  good: 'Verbonden',
}

export const ELEMENT_LABELS: Readonly<Record<GuardianElement, string>> = {
  fire: 'Vuur',
  wind: 'Wind',
  ice: 'IJs',
  water: 'Water',
}

/** "Wachter van het vuur": for screen readers and the sender of a message of an unknown guardian. */
export const ELEMENT_GUARDIAN: Readonly<Record<GuardianElement, string>> = {
  fire: 'Wachter van het vuur',
  wind: 'Wachter van de wind',
  ice: 'Wachter van het ijs',
  water: 'Wachter van het water',
}

/**
 * CSS color per element. Fire and ice have a token; water and wind fall back to ice and the muted ink until
 * `--element-water` and `--element-wind` exist in the tokens (asked for in the sprint 5 integration).
 */
export const ELEMENT_COLORS: Readonly<Record<GuardianElement, string>> = {
  fire: 'var(--element-fire)',
  wind: 'var(--element-wind, var(--muted-foreground))',
  ice: 'var(--element-ice)',
  water: 'var(--element-water, var(--element-ice))',
}

export const METER_LABELS: Readonly<Record<MeterKey, string>> = {
  temperature: 'Temperatuur',
  compass: 'Kompas',
  battery: 'Batterij',
  connection: 'Verbinding',
  movement: 'Beweging',
  location: 'Plaats',
  light: 'Licht',
  microphone: 'Microfoon',
  camera: 'Camera',
}

/** The three round meters; the other six keys are lamps. */
export const DIAL_KEYS = ['temperature', 'compass', 'battery'] as const satisfies readonly MeterKey[]
export type DialKey = (typeof DIAL_KEYS)[number]

export function isDialKey(key: MeterKey): key is DialKey {
  return (DIAL_KEYS as readonly MeterKey[]).includes(key)
}

/** A lamp: `ok` gold ✓, `alert` red blinking !, `off` dim –, `repair` dim ✕ (needs a repair). */
export type LampState = 'ok' | 'alert' | 'off' | 'repair'

export function lampState(meter: Console['meters'][number]): LampState {
  if (meter.state === 'needs_repair') return 'repair'
  if (meter.value === 'weak') return 'alert'
  if (meter.value === 'none' || meter.value === 'idle') return 'off'
  return 'ok'
}

/** A piece of a message: shown as is, or hidden (the screen shows one ▒ per hidden character). */
export interface MessagePart {
  text: string
  hidden: boolean
}

/** Small deterministic generator (mulberry32), seeded with the message id. */
function seeded(seed: number): () => number {
  let state = seed >>> 0
  return () => {
    state = (state + 0x6d2b79f5) >>> 0
    let t = state
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/**
 * Splits a message into what came through and what did not: about `100 - clarity` percent of the characters is
 * hidden, in runs of 2 to 5. The same id and clarity always give the same result, so the ▒ do not jump around on
 * every refresh. Clarity 100 (all of sprint 5) gives the whole text.
 */
export function garbleMessage(text: string, clarity: number, id: number): MessagePart[] {
  const keep = Math.min(100, Math.max(0, clarity)) / 100
  if (keep >= 1 || text.length === 0) return [{ text, hidden: false }]
  const random = seeded(id * 2654435761)
  const parts: MessagePart[] = []
  let index = 0
  while (index < text.length) {
    const length = Math.min(text.length - index, 2 + Math.floor(random() * 4))
    const hidden = random() >= keep
    const chunk = text.slice(index, index + length)
    const last = parts[parts.length - 1]
    if (last && last.hidden === hidden) last.text += chunk
    else parts.push({ text: chunk, hidden })
    index += length
  }
  return parts
}

/** Whether something of the message did not come through ("bericht half doorgekomen"). */
export function isGarbled(message: Pick<PlayerMessage, 'clarity'>): boolean {
  return message.clarity < 100
}

/** Sender of a message: the communicator itself, the name of a revealed guardian, or "Wachter van de wind". */
export function messageSender(
  message: Pick<PlayerMessage, 'guardian_element'>,
  guardians: Console['guardians'],
): string {
  if (message.guardian_element === null) return 'Communicator'
  const guardian = guardians.find((g) => g.element === message.guardian_element)
  return guardian?.name ?? ELEMENT_GUARDIAN[message.guardian_element]
}

/** A clock time in Dutch ("16:10"), in the time zone of the browser. */
export function clockTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('nl-NL', { hour: '2-digit', minute: '2-digit' })
}
