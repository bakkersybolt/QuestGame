/**
 * The player and the screens of the player (#2 Controlescherm, #11 Kaart), as the backend returns them
 * (`backend/app/schemas/player.py`, `console.py`, `player_map.py`). Generated in `schema.d.ts`.
 */
import type { components } from './schema'

type Schemas = components['schemas']

/** `buddy_element` and `onboarded_at` stay null until the first link with a communicator. */
export type Player = Schemas['PlayerRead']
/** PUT /player replaces name and age (age may be null). */
export type PlayerUpdate = Schemas['PlayerUpdate']

/** Everything for #2 in one answer; the stream `/console/stream` only says "fetch again". */
export type Console = Schemas['ConsoleRead']
export type Guardian = Schemas['GuardianRead']
export type GuardianElement = Schemas['GuardianElement']
export type GuardianStatus = Schemas['GuardianStatus']
/** Value only for a working meter: battery %, movement `active`/`idle`, connection `good`/`weak`/`none`. */
export type Meter = Schemas['MeterRead']
export type MeterKey = Schemas['MeterKey']
export type MeterState = Schemas['MeterState']
export type Quest = Schemas['QuestRead']
export type PlayerMessage = Schemas['PlayerMessageRead']
export type ConsoleDevice = Schemas['ConsoleDevice']
/** Whether the log of the communicator is coming in (#2 "Log komt binnen"). */
export type ConsoleSync = Schemas['ConsoleSync']
/** The step of the open quest in the series after the first contact (1-based), or null outside the series. */
export type ConsoleSeries = Schemas['ConsoleSeries']

/** #11: places without address or coordinates; the map itself is `GET /play-area/map.svg`. */
export type PlayerMap = Schemas['PlayerMapRead']
export type PlayerMapPlace = Schemas['PlayerMapPlace']

/** POST /player/test-quest (admin, #9): a go_to_place quest to a place; `radius_m` 5-30, default 10. */
export type TestQuestCreate = Schemas['TestQuestCreate']
/** The open test quest, with the instruction the player sees on #2. */
export type TestQuestRead = Schemas['TestQuestRead']

/** The live signal on `/console/stream`. */
export interface ConsoleEvent {
  type: 'console'
}
