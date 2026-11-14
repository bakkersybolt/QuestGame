/**
 * #12 Metingen (sprint 6b; admin only): the tiles "Nu", the timeline, the game events and the game settings, as
 * the backend returns them (`backend/app/schemas/metrics.py`, `backend/app/schemas/game_settings.py`). Generated
 * in `schema.d.ts`.
 *
 * Display rules (build plan sprint 6b): times in UTC from the API, shown in Europe/Amsterdam; the outdoor score
 * with 2 decimals, `fraction` with 4.
 */
import type { components } from './schema'

type Schemas = components['schemas']

/** `minute`, `15m`, `hour` or `day`; without one the backend picks it from the period (`defaultResolution`). */
export type Resolution = Schemas['Resolution']
/** What happened in the game (`energy_changed`, `quest_opened`, …), append only. */
export type GameEvent = Schemas['GameEventRead']
export type GameEventKind = Schemas['GameEventKind']
/** GET /metrics/now: the tiles. */
export type MetricsNow = Schemas['MetricsNowRead']
/** GET /metrics/timeline: sensors, derived values, game events and the quests that come next. */
export type Timeline = Schemas['TimelineRead']
export type SensorSlot = Schemas['SensorSlot']
export type TimelineRun = Schemas['TimelineRun']
export type TimelineOuting = Schemas['TimelineOuting']
export type UpcomingQuest = Schemas['UpcomingQuest']

/** Query of GET /metrics/timeline; `from`/`to` ISO times (UTC), `device` a device_id. */
export interface TimelineQuery {
  from: string
  to: string
  device?: string
  resolution?: Resolution
}

/** The live event on `/devices/stream` for every game event. */
export type GameEventMessage = { type: 'game_event' } & GameEvent

/** Game settings (tab Instellingen). */
export type GameSettingGroup = Schemas['SettingGroup']
export type GameSetting = Schemas['GameSettingRead']
export type GameSettings = Schemas['GameSettingsRead']
export type GameSettingsVersion = Schemas['GameSettingsVersionRead']
/** Chosen values per key; a key left out keeps its default. */
export type GameSettingsValues = Schemas['GameSettingsValuesIn']
export type GameSettingsPreviewRequest = Schemas['GameSettingsPreviewRequest']
export type GameSettingsPreview = Schemas['GameSettingsPreviewRead']
export type PreviewOuting = Schemas['PreviewOuting']
export type GameSettingsUpdate = Schemas['GameSettingsUpdate']
export type GameSettingsSaved = Schemas['GameSettingsSaved']
/** "Alleen nieuwe rondjes" (`none`) or "Ook alle bestaande rondjes" (`all`). */
export type Recalculate = Schemas['Recalculate']
