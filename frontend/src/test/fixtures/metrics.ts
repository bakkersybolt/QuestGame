/**
 * #12 Metingen per screen state (sprint 6b), typed with `@/types`. The afternoon follows the sample log in
 * `backend/tests/fixtures/log_chunks/` and the factory `make_afternoon_with_outing`: linked at 13:55 UTC, the
 * outing 14:10–14:22 (3 runs of 22 s, run_intervals 3/3, +30 to 35%) evaluated at 14:30, and a second outing
 * from 14:40 that is still `receiving`. The communicator is offline.
 */
import type {
  GameEvent,
  GameEventMessage,
  GameSetting,
  GameSettingGroup,
  GameSettings,
  GameSettingsPreview,
  GameSettingsVersion,
  MetricsNow,
  SensorSlot,
  Timeline,
} from '@/types'

const DAY = '2026-11-07'
const at = (time: string): string => `${DAY}T${time}:00Z`

// --- Game events -------------------------------------------------------------------------------------------

function event(id: number, time: string, kind: GameEvent['kind'], fields: Partial<GameEvent> = {}): GameEvent {
  return {
    id,
    player_id: 1,
    occurred_at: at(time),
    kind,
    energy_before: null,
    energy_after: null,
    quest_id: null,
    outing_id: null,
    message_id: null,
    detail: null,
    ...fields,
  }
}

export const afternoonEvents: GameEvent[] = [
  event(1, '13:55', 'energy_changed', { energy_after: 5, detail: { reason: 'start' } }),
  event(2, '13:55', 'quest_opened', { quest_id: 1 }),
  event(3, '13:55', 'message_received', { message_id: 1 }),
  event(4, '13:55', 'mode_changed', { detail: { mode: 'low_energy', device_id: 'comm-1' } }),
  event(5, '14:30', 'energy_changed', { energy_before: 5, energy_after: 35, quest_id: 1, outing_id: 1 }),
  event(6, '14:30', 'quest_completed', { quest_id: 1, outing_id: 1 }),
  event(7, '14:30', 'quest_opened', { quest_id: 2, outing_id: 1 }),
]

/** A live game event as `/devices/stream` sends it. */
export const liveGameEvent: GameEventMessage = {
  type: 'game_event',
  ...event(8, '14:45', 'message_received', { message_id: 2, detail: { template_key: 'onboarding_first_contact' } }),
}

// --- GET /metrics/now ----------------------------------------------------------------------------------------

/** No communicator, no player yet. */
export const nowEmpty: MetricsNow = {
  device: null,
  energy: null,
  quest: null,
  battery: null,
  sensors: { not_ok: 0, first: null },
}

/** After the afternoon: offline, 35% (+30 from the outing), the first step of the series open. */
export const nowAfternoon: MetricsNow = {
  device: { device_id: 'comm-1', name: 'Communicator', online: false, last_seen_at: at('14:50'), firmware: '0.6.0' },
  energy: { value: 35, last_change: afternoonEvents[4]! },
  quest: {
    id: 2,
    quest_type: 'be_outside',
    instruction: 'Blijf 10 minuten buiten. Je communicator vangt dan meer signaal op.',
    reward: 25,
    series_step: 1,
    series_total: 3,
  },
  battery: { pct: 76, measured_at: at('14:50'), hours_left: 9.5 },
  sensors: { not_ok: 1, first: 'Camera: niet gevonden' },
}

// --- GET /metrics/timeline -----------------------------------------------------------------------------------

function slot(minute: number, outside: boolean, run = 0): SensorSlot {
  const time = `14:${String(minute).padStart(2, '0')}`
  return {
    start: at(time),
    activity: outside ? { s: 5, w: 55 - run, r: run } : { s: 60, w: 0, r: 0 },
    steps: outside ? 110 : 0,
    values: {
      gps_sats: outside ? { avg: 8, min: 7, max: 9 } : { avg: 1, min: 0, max: 2 },
      wifi_rssi: outside ? null : { avg: -62, min: -65, max: -60 },
      temp_c: { avg: outside ? 9.5 : 20.5, min: outside ? 9 : 20, max: outside ? 10 : 21 },
      humidity: { avg: outside ? 85 : 45, min: outside ? 84 : 44, max: outside ? 86 : 46 },
      battery_pct: { avg: 78, min: 78, max: 78 },
      steps: outside ? { avg: 1.83, min: 0, max: 4 } : { avg: 0, min: 0, max: 0 },
      target_distance_m: null,
    },
    weather: { temp_c: 9.8, humidity: 86 },
  }
}

/** 14:05–14:27: 5 indoor minutes, the outing 14:10–14:22 with runs at minutes 2, 5 and 8–9, then indoors. */
const afternoonSlots: SensorSlot[] = Array.from({ length: 23 }, (_, i) => {
  const minute = 5 + i
  const outside = minute >= 10 && minute < 22
  const runs: Record<number, number> = { 12: 21, 15: 22, 18: 10, 19: 12 }
  return slot(minute, outside, runs[minute] ?? 0)
})

/** No measurements in the period. */
export const timelineEmpty: Timeline = {
  from: at('14:00'),
  to: at('15:00'),
  resolution: 'minute',
  device_id: 'comm-1',
  sensors: [],
  derived: { outdoor_score: [], runs: [], outings: [] },
  game: { state_at_from: { comm_energy: null, open_quest_id: null, mode: null }, events: [] },
  upcoming: [],
}

/** 14:00–15:00 per minute: the evaluated outing, its runs, the energy stair 5 → 35 and the outing still receiving. */
export const timelineAfternoon: Timeline = {
  from: at('14:00'),
  to: at('15:00'),
  resolution: 'minute',
  device_id: 'comm-1',
  sensors: afternoonSlots,
  derived: {
    outdoor_score: afternoonSlots.map((s) => ({
      start: s.start,
      outdoor_score: s.values.wifi_rssi === null ? (s.start === at('14:10') ? 0.65 : 1) : 0,
    })),
    runs: [
      { start: '2026-11-07T14:12:05Z', end: '2026-11-07T14:12:27Z', counts: true },
      { start: '2026-11-07T14:15:20Z', end: '2026-11-07T14:15:42Z', counts: true },
      { start: '2026-11-07T14:18:50Z', end: '2026-11-07T14:19:12Z', counts: true },
    ],
    outings: [
      {
        id: 1,
        started_at: at('14:10'),
        ended_at: at('14:22'),
        status: 'evaluated',
        passed: true,
        settings_version: 0,
        evaluated_at: at('14:30'),
        log_received_at: at('14:29'),
      },
      {
        id: 2,
        started_at: at('14:40'),
        ended_at: null,
        status: 'receiving',
        passed: null,
        settings_version: null,
        evaluated_at: null,
        log_received_at: null,
      },
    ],
  },
  game: {
    state_at_from: { comm_energy: 5, open_quest_id: 1, mode: 'low_energy' },
    events: afternoonEvents.filter((e) => e.occurred_at >= at('14:00')),
  },
  upcoming: [
    {
      quest_type: 'stand_still',
      instruction: 'Sta 30 tellen helemaal stil. Dan kan de communicator Overzij beter horen.',
      reward: 15,
    },
    { quest_type: 'run_intervals', instruction: 'Ren 4 keer kort, telkens 20 tellen.', reward: 25 },
  ],
}

// --- Game settings -------------------------------------------------------------------------------------------

function setting(
  key: string,
  group: GameSettingGroup,
  value: number,
  min: number,
  max: number,
  step: number,
  unit: string,
  label: string,
  help: string,
): GameSetting {
  return { key, group, value, default: value, min, max, step, unit, label, help }
}

/** The definitions of `backend/app/services/game_settings_defs.py` with their defaults. */
const defaultSettings: GameSetting[] = [
  setting(
    'sats_full',
    'outdoor_score',
    6,
    1,
    20,
    1,
    'satellieten',
    'Satellieten volledig',
    'Vanaf zoveel GPS-satellieten telt het signaal helemaal als buiten.',
  ),
  setting(
    'sats_half',
    'outdoor_score',
    3,
    0,
    20,
    1,
    'satellieten',
    'Satellieten half',
    'Vanaf zoveel satellieten (maar minder dan volledig) telt het signaal half als buiten.',
  ),
  setting(
    'wifi_weak_dbm',
    'outdoor_score',
    -80,
    -100,
    -40,
    1,
    'dBm',
    'Wifi-grens',
    'Thuis-wifi zwakker dan dit telt half als buiten; niet gezien telt helemaal.',
  ),
  setting(
    'temp_max_diff_c',
    'outdoor_score',
    3,
    0.5,
    15,
    0.5,
    '°C',
    'Temperatuurmarge',
    'Scheelt de gemeten temperatuur hooguit zoveel met het weer, dan wijst dat op buiten.',
  ),
  setting(
    'humidity_max_diff',
    'outdoor_score',
    15,
    1,
    50,
    0.5,
    '%-punt',
    'Vochtmarge',
    'Scheelt de gemeten luchtvochtigheid hooguit zoveel met het weer, dan wijst dat op buiten.',
  ),
  setting(
    'weight_sats',
    'outdoor_score',
    0.35,
    0,
    1,
    0.05,
    '',
    'Gewicht satellieten',
    'Hoe zwaar de satellieten meetellen in de buiten-score.',
  ),
  setting(
    'weight_wifi',
    'outdoor_score',
    0.35,
    0,
    1,
    0.05,
    '',
    'Gewicht wifi',
    'Hoe zwaar de thuis-wifi meetelt in de buiten-score.',
  ),
  setting(
    'weight_temp',
    'outdoor_score',
    0.2,
    0,
    1,
    0.05,
    '',
    'Gewicht temperatuur',
    'Hoe zwaar de temperatuur meetelt in de buiten-score.',
  ),
  setting(
    'weight_humidity',
    'outdoor_score',
    0.1,
    0,
    1,
    0.05,
    '',
    'Gewicht luchtvochtigheid',
    'Hoe zwaar de luchtvochtigheid meetelt in de buiten-score.',
  ),
  setting(
    'outdoor_threshold',
    'outdoor_score',
    0.5,
    0.05,
    1,
    0.05,
    '',
    'Buiten vanaf',
    'Een minuut met minstens deze buiten-score telt als buiten.',
  ),
  setting(
    'outing_close_indoor_minutes',
    'outings',
    5,
    1,
    60,
    1,
    'min',
    'Sluiten na binnenminuten',
    'Na zoveel binnenminuten op rij is een rondje afgelopen.',
  ),
  setting(
    'max_gap_minutes',
    'outings',
    2,
    0,
    30,
    1,
    'min',
    'Gat dat erbij hoort',
    'Zoveel binnenminuten tussen twee buitenminuten horen nog bij hetzelfde rondje.',
  ),
  setting(
    'min_outdoor_minutes',
    'outings',
    2,
    1,
    30,
    1,
    'min',
    'Kortste rondje',
    'Een rondje telt pas mee met minstens zoveel buitenminuten.',
  ),
  setting(
    'receiving_idle_minutes',
    'outings',
    10,
    1,
    120,
    1,
    'min',
    'Stilte tot sluiten',
    'Komt er zolang geen logstuk binnen, dan wordt het rondje afgesloten met wat er is.',
  ),
  setting(
    'run_tolerance_s',
    'runs',
    2,
    0,
    20,
    1,
    's',
    'Marge op de duur',
    'Een renstuk telt mee als het hooguit zoveel seconden korter is dan gevraagd.',
  ),
  setting(
    'max_gap_seconds',
    'runs',
    2,
    0,
    20,
    1,
    's',
    'Gaten binnen een renstuk',
    'Zoveel seconden iets anders binnen een renstuk of stilstuk horen er nog bij.',
  ),
  setting(
    'start_comm_energy',
    'energy',
    5,
    0,
    100,
    1,
    '%',
    'Startenergie',
    'De communicatie-energie bij het koppelen en na opnieuw beginnen.',
  ),
  setting(
    'onboarding_quest_reward',
    'energy',
    30,
    1,
    100,
    1,
    '%',
    'Eerste opdracht',
    'De energie voor de eerste opdracht na het koppelen.',
  ),
  setting(
    'series_reward_1',
    'energy',
    25,
    1,
    100,
    1,
    '%',
    'Reeks stap 1 (10 min buiten)',
    'De energie voor de eerste opdracht van de reeks na het eerste contact.',
  ),
  setting(
    'series_reward_2',
    'energy',
    15,
    1,
    100,
    1,
    '%',
    'Reeks stap 2 (30 tellen stil)',
    'De energie voor de tweede opdracht van de reeks.',
  ),
  setting(
    'series_reward_3',
    'energy',
    25,
    1,
    100,
    1,
    '%',
    'Reeks stap 3 (4 keer rennen)',
    'De energie voor de derde opdracht van de reeks.',
  ),
  setting(
    'first_contact_energy',
    'energy',
    35,
    1,
    100,
    1,
    '%',
    'Grens voor het eerste contact',
    'Komt de energie voor het eerst op of boven deze grens, dan maakt het maatje contact.',
  ),
]

/** No row yet: version 0, every value its default. */
export const settingsVersion0: GameSettings = {
  version: 0,
  note: null,
  created_at: null,
  settings: defaultSettings,
}

/** Version 2 active: the wifi limit to −75 (version 1 set it to −70). */
export const settingsVersion2: GameSettings = {
  version: 2,
  note: 'wifi-grens naar −75',
  created_at: '2026-11-14T10:00:00Z',
  settings: defaultSettings.map((s) => (s.key === 'wifi_weak_dbm' ? { ...s, value: -75 } : s)),
}

export const settingsVersions: GameSettingsVersion[] = [
  {
    version: 2,
    note: 'wifi-grens naar −75',
    created_at: '2026-11-14T10:00:00Z',
    is_active: true,
    changes: [{ key: 'wifi_weak_dbm', before: -70, after: -75 }],
  },
  {
    version: 1,
    note: 'wifi-grens naar −70',
    created_at: '2026-11-13T20:00:00Z',
    is_active: false,
    changes: [{ key: 'wifi_weak_dbm', before: -80, after: -70 }],
  },
]

/** "Proberen" with a stricter wifi limit: the partial outing no longer passes; the receiving one is skipped. */
export const previewOneChanges: GameSettingsPreview = {
  outings: [
    {
      outing_id: 3,
      started_at: '2026-11-08T15:00:00Z',
      quest_type: 'be_outside',
      old: { outdoor_seconds: 600, runs: 0, fraction: 1, passed: true },
      new: { outdoor_seconds: 480, runs: 0, fraction: 0.8, passed: false },
      passed_changed: true,
    },
    {
      outing_id: 1,
      started_at: at('14:10'),
      quest_type: 'run_intervals',
      old: { outdoor_seconds: 720, runs: 3, fraction: 1, passed: true },
      new: { outdoor_seconds: 720, runs: 3, fraction: 1, passed: true },
      passed_changed: false,
    },
  ],
  skipped_receiving: 1,
}
