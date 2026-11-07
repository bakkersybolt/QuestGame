/**
 * #6 Rondjes and #7 Rondje per state (sprint 6), typed with `@/types`. The numbers come from the sample log in
 * `backend/tests/fixtures/log_chunks/` (`expected.json`): `afternoon` is the outing with 3 runs of 22 s,
 * `partial` the one with runs of 18, 25 and 15 s (2 of 3 count), `one_run` the follow-up with 1 run.
 */
import type { Outing, OutingList, OutingListItem, OutingResult, Quest, TimelineMinute } from '@/types'

import type { ApiErrorFixture } from './console'
import { firstQuest, followUpQuest } from './console'

const DEVICE = { device_id: 'comm-1', device_name: 'Communicator' } as const

/** Seconds still/walking/running per minute (`TimelineMinute.activity`). */
function minute(index: number, s: number, w: number, r: number, outdoorScore = 1): TimelineMinute {
  return { minute: index, activity: { s, w, r }, outdoor_score: outdoorScore }
}

/** `afternoon`: 12 minutes, the first at the doorstep (score 0.65; 0.5 without weather). */
export const afternoonTimeline: TimelineMinute[] = [
  minute(0, 5, 55, 0, 0.65),
  minute(1, 5, 55, 0),
  minute(2, 5, 34, 21),
  minute(3, 5, 55, 0),
  minute(4, 5, 55, 0),
  minute(5, 0, 38, 22),
  minute(6, 5, 55, 0),
  minute(7, 5, 55, 0),
  minute(8, 5, 45, 10),
  minute(9, 5, 43, 12),
  minute(10, 5, 55, 0),
  minute(11, 5, 55, 0),
]

/** `partial`: 11 minutes, minute 6 in the shed (indoors, score 0: a gap that belongs to the outing). */
export const partialTimeline: TimelineMinute[] = [
  minute(0, 5, 55, 0),
  minute(1, 5, 39, 16),
  minute(2, 5, 55, 0),
  minute(3, 5, 55, 0),
  minute(4, 0, 35, 25),
  minute(5, 5, 55, 0),
  minute(6, 48, 10, 0, 0),
  minute(7, 5, 55, 0),
  minute(8, 5, 40, 15),
  minute(9, 5, 55, 0),
  minute(10, 5, 55, 0),
]

/** The first quest as the outing shows it after the evaluation. */
const firstQuestCompleted: Quest = { ...firstQuest, status: 'completed' }
const firstQuestPartial: Quest = { ...firstQuest, status: 'partial' }

const afternoonResult: OutingResult = {
  outdoor_seconds: 720,
  steps: 1395,
  runs: [
    { start_s: 125, duration_s: 22 },
    { start_s: 320, duration_s: 22 },
    { start_s: 530, duration_s: 22 },
  ],
  passed: true,
  energy_gained: 30,
  fraction: 1,
  details: [{ requirement: 'runs', asked: 3, measured: 3, met: true }],
  weather_used: true,
}

/** #7 evaluated, run_intervals 3/3: +30 energy. */
export const outingEvaluated: Outing = {
  id: 4,
  ...DEVICE,
  status: 'evaluated',
  started_at: '2026-11-07T14:10:00Z',
  ended_at: '2026-11-07T14:22:00Z',
  quest: firstQuestCompleted,
  result: afternoonResult,
  timeline: afternoonTimeline,
  chunks_received: 28,
}

/** #7 partly done, run_intervals 2/3 (the 15 s run is too short): +20 energy, a follow-up was made. */
export const outingPartial: Outing = {
  id: 1,
  ...DEVICE,
  status: 'evaluated',
  started_at: '2026-11-07T15:03:00Z',
  ended_at: '2026-11-07T15:14:00Z',
  quest: firstQuestPartial,
  result: {
    outdoor_seconds: 600,
    steps: 1186,
    runs: [
      { start_s: 70, duration_s: 18 },
      { start_s: 270, duration_s: 25 },
      { start_s: 495, duration_s: 15 },
    ],
    passed: false,
    energy_gained: 20,
    fraction: 0.6667,
    details: [{ requirement: 'runs', asked: 3, measured: 2, met: false }],
    weather_used: true,
  },
  timeline: partialTimeline,
  chunks_received: 19,
}

/** #7 while chunks come in: "Stukken komen binnen (12 ontvangen)", no result, "Opnieuw berekenen" off. */
export const outingReceiving: Outing = {
  id: 5,
  ...DEVICE,
  status: 'receiving',
  started_at: '2026-11-07T15:20:00Z',
  ended_at: null,
  quest: firstQuest,
  result: null,
  timeline: [],
  chunks_received: 12,
}

/** #7 calculated without weather (Open-Meteo failed): "Zonder weergegevens berekend". */
export const outingNoWeather: Outing = {
  ...outingEvaluated,
  id: 6,
  result: { ...afternoonResult, weather_used: false },
  timeline: afternoonTimeline.map((row) => (row.minute === 0 ? { ...row, outdoor_score: 0.5 } : row)),
}

/** GET /outings/{id} for an outing that is gone: "Dit rondje bestaat niet meer." */
export const outingNotFound: ApiErrorFixture = { status: 404, detail: 'Dit rondje bestaat niet meer' }
/** POST /outings/{id}/evaluate while receiving. */
export const outingStillReceiving: ApiErrorFixture = {
  status: 409,
  detail: 'Dit rondje loopt nog. Wacht tot alle stukken binnen zijn',
}

/** #6 without outings ("Nog geen rondjes"). */
export const outingsEmpty: OutingList = { items: [], total: 0 }

/** The follow-up "Nog 1 keer rennen" done with `one_run`: 4 minutes, 1 run of 21 s, +10. */
const oneRunItem: OutingListItem = {
  id: 3,
  ...DEVICE,
  status: 'evaluated',
  started_at: '2026-11-07T16:02:00Z',
  ended_at: '2026-11-07T16:06:00Z',
  quest_type: followUpQuest.quest_type,
  outdoor_seconds: 240,
  run_count: 1,
  passed: true,
  fraction: 1,
  energy_gained: 10,
}

/** A short walk without an open quest, closed but not evaluated yet. */
const closedWithoutQuestItem: OutingListItem = {
  id: 2,
  ...DEVICE,
  status: 'closed',
  started_at: '2026-11-07T15:40:00Z',
  ended_at: '2026-11-07T15:43:00Z',
  quest_type: null,
  outdoor_seconds: null,
  run_count: null,
  passed: null,
  fraction: null,
  energy_gained: null,
}

const partialItem: OutingListItem = {
  id: outingPartial.id,
  ...DEVICE,
  status: outingPartial.status,
  started_at: outingPartial.started_at,
  ended_at: outingPartial.ended_at,
  quest_type: 'run_intervals',
  outdoor_seconds: 600,
  run_count: 3,
  passed: false,
  fraction: 0.6667,
  energy_gained: 20,
}

/** #6 with 3 outings, newest first: evaluated and done, closed without quest, evaluated and partly done. */
export const outingsPage: OutingList = {
  items: [oneRunItem, closedWithoutQuestItem, partialItem],
  total: 3,
}
