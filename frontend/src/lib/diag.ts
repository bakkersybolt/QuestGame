/**
 * The diagnosis of a part (topic `diag`, command `diag`) on the Debug tab: which parts have one, what the keys
 * mean, the course of every number, and the satellites in view from the GSV sentences of the GPS.
 * The NMEA sentences never hold a position: the firmware removes it before sending (firmware/lib/nmea).
 */
import type { ComponentId, RawMessage } from '@/types/device'

/** Parts that can send a diag message (diag_components in the contract). */
export const DIAG_PARTS = ['gps', 'microphone'] as const satisfies readonly ComponentId[]
export type DiagPart = (typeof DIAG_PARTS)[number]

export function hasDiag(id: string): id is DiagPart {
  return (DIAG_PARTS as readonly string[]).includes(id)
}

/** How long one diag command runs (seconds); the firmware stops by itself after this. */
export const DIAG_SECONDS = 120

export type DiagValue = number | string | boolean | string[]
export type DiagData = Record<string, DiagValue>

/** A short Dutch explanation per key; unknown keys are shown as they are. */
export const DIAG_LABELS: Record<string, string> = {
  // GPS
  started: 'Gestart',
  i2c_answers: 'Antwoordt op I2C',
  module_id: 'Id van de module (32 = L76K)',
  sats_used: 'Satellieten gebruikt',
  sats_in_view: 'Satellieten in zicht',
  max_snr: 'Sterkste signaal (dB-Hz)',
  fix_quality: 'Fix (0 = geen)',
  fix_mode: 'Fix-modus (1 geen, 2 2D, 3 3D)',
  hdop: 'HDOP (lager = beter)',
  gnss_mode: 'Systemen (7 = GPS+BeiDou+GLONASS)',
  utc: 'UTC-tijd van de module',
  date: 'Datum van de module',
  nmea_utc: 'UTC-tijd uit NMEA',
  reads: 'I2C-lezingen',
  read_errors: 'I2C-fouten',
  nmea_cycles: 'NMEA-rondes',
  nmea_empty: 'Lege NMEA-rondes',
  nmea_bytes: 'NMEA-bytes (laatste ronde)',
  nmea_dropped: 'Zinnen weggegooid (filter)',
  test_running: 'Satelliettest loopt',
  // Microphone
  running: 'Loopt',
  clk_pin: 'CLK-pin',
  data_pin: 'DATA-pin',
  channel: 'Kanaal',
  swapped: 'Draden omgewisseld',
  level_dbfs: 'Niveau (dBFS)',
  mean: 'Gemiddelde (DC)',
  min: 'Minimum (venster)',
  max: 'Maximum (venster)',
  window_samples: 'Samples per venster',
  silent_windows: 'Stille vensters op rij',
  i2s_reads: 'I2S-lezingen',
  i2s_errors: 'I2S-fouten',
  i2s_bytes: 'I2S-bytes',
  probes: 'Proeven gedaan',
  last_probe_s: 'Laatste proef (s geleden)',
  probe_1: 'Proef 1',
  probe_1_l_range: 'Proef 1: bereik L',
  probe_1_r_range: 'Proef 1: bereik R',
  probe_1_clk_toggles: 'Proef 1: klokwisselingen',
  probe_1_data_toggles: 'Proef 1: datawisselingen',
  probe_2: 'Proef 2',
  probe_2_l_range: 'Proef 2: bereik L',
  probe_2_r_range: 'Proef 2: bereik R',
  probe_2_clk_toggles: 'Proef 2: klokwisselingen',
  probe_2_data_toggles: 'Proef 2: datawisselingen',
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export interface DiagSample {
  seq: number
  at: string
  data: DiagData
}

/** The valid diag messages of one part, oldest first. */
export function diagSamples(messages: RawMessage[], part: string): DiagSample[] {
  const samples: DiagSample[] = []
  for (const m of messages) {
    if (m.kind !== 'diag' || !m.valid || !isRecord(m.parsed)) continue
    if (m.parsed.component !== part || !isRecord(m.parsed.data)) continue
    samples.push({ seq: m.seq, at: m.at, data: m.parsed.data as DiagData })
  }
  return samples
}

/** The course of every numeric key over the samples (at most `max` values per key). */
export function diagHistory(samples: DiagSample[], max = 120): Record<string, number[]> {
  const history: Record<string, number[]> = {}
  for (const sample of samples.slice(-max)) {
    for (const [key, value] of Object.entries(sample.data)) {
      const number = typeof value === 'boolean' ? Number(value) : value
      if (typeof number !== 'number' || !Number.isFinite(number)) continue
      ;(history[key] ??= []).push(number)
    }
  }
  return history
}

export interface Satellite {
  /** Talker of the sentence: GP GPS, BD/GB BeiDou, GL GLONASS, GA Galileo. */
  system: string
  id: string
  elevation: number | null
  azimuth: number | null
  /** Signal/noise in dB-Hz; null when the satellite is seen but not received. */
  snr: number | null
}

const SYSTEMS: Record<string, string> = {
  GP: 'GPS',
  BD: 'BeiDou',
  GB: 'BeiDou',
  GL: 'GLONASS',
  GA: 'Galileo',
  GN: 'Gemengd',
}

const toNumber = (field: string | undefined): number | null =>
  field === undefined || field === '' ? null : Number.isFinite(Number(field)) ? Number(field) : null

/** The satellites in view from the GSV sentences (id, elevation, azimuth and signal), strongest first. */
export function satellitesFromNmea(lines: unknown): Satellite[] {
  if (!Array.isArray(lines)) return []
  const satellites: Satellite[] = []
  for (const line of lines) {
    if (typeof line !== 'string' || !/^\$..GSV,/.test(line)) continue
    const fields = line.split('*')[0]!.split(',')
    const system = SYSTEMS[line.slice(1, 3)] ?? line.slice(1, 3)
    // $xxGSV,total,number,in view, then per satellite: id, elevation, azimuth, signal. NMEA 4.1 (the L76K) adds
    // one signal id at the end: only full groups of four are satellites
    for (let f = 4; f + 3 < fields.length; f += 4) {
      if (!fields[f]) continue
      satellites.push({
        system,
        id: fields[f]!,
        elevation: toNumber(fields[f + 1]),
        azimuth: toNumber(fields[f + 2]),
        snr: toNumber(fields[f + 3]),
      })
    }
  }
  return satellites.sort((a, b) => (b.snr ?? -1) - (a.snr ?? -1))
}

export function formatDiagValue(value: DiagValue): string {
  if (Array.isArray(value)) return `${value.length} regels`
  if (typeof value === 'number') return value.toLocaleString('nl-NL', { maximumFractionDigits: 2 })
  return String(value)
}
