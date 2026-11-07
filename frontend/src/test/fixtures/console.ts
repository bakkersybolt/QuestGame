/**
 * The screens of the player (#2 Controlescherm, #11 Kaart) and the blocks of the admin (#8, #9 Koppeling) per
 * state, typed with `@/types`. The same state as `make_linked_player` in `backend/tests/factories.py`: right after
 * the first player login (Besluiten "Koppelen" and "Meters bij de start", sprint 5 build plan).
 */
import type { Console, Device, Meter, Player, PlayerMap } from '@/types'

import { makeDevice } from './device'

/** A time in a REST response (Pydantic writes UTC with `Z`). */
export const LINKED_AT = '2026-11-07T15:00:00Z'
export const LAST_SEEN_AT = '2026-11-07T15:02:00Z'

/** An API error answer for a fixture state that is not a 200 (e.g. 409 on GET /console). */
export interface ApiErrorFixture {
  status: number
  detail: string
}

/** The player before the first link (as `ensure_player` makes it at startup). */
export const playerNew: Player = {
  id: 1,
  name: 'Speler',
  age: null,
  comm_energy: 5,
  buddy_element: null,
  onboarded_at: null,
}

/** The player right after the first link: buddy of the autumn (wind), energy 5%. */
export const playerOnboarded: Player = {
  ...playerNew,
  name: 'Sam',
  age: 9,
  buddy_element: 'wind',
  onboarded_at: LINKED_AT,
}

/** Battery, movement and connection work at the start; the other six need a repair (no value). */
export const metersAtStart: Meter[] = [
  { key: 'temperature', state: 'needs_repair', value: null },
  { key: 'compass', state: 'needs_repair', value: null },
  { key: 'battery', state: 'working', value: 87 },
  { key: 'connection', state: 'working', value: 'weak' },
  { key: 'movement', state: 'working', value: 'active' },
  { key: 'location', state: 'needs_repair', value: null },
  { key: 'light', state: 'needs_repair', value: null },
  { key: 'microphone', state: 'needs_repair', value: null },
  { key: 'camera', state: 'needs_repair', value: null },
]

/** #2 just linked, first quest open: the alert "Energie laag!" with "Ik ga rennen!". */
export const consoleFirstQuest: Console = {
  player: playerOnboarded,
  rank: 'Nieuwe wachter',
  guardians: [
    { element: 'fire', status: 'offline', name: null },
    { element: 'wind', status: 'offline', name: null },
    { element: 'ice', status: 'offline', name: null },
    { element: 'water', status: 'offline', name: null },
  ],
  meters: metersAtStart,
  quest: {
    id: 1,
    source: 'onboarding',
    quest_type: 'run_intervals',
    params: { runs: 3, seconds: 20 },
    instruction: 'Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee.',
    energy_reward: 30,
    status: 'open',
    created_at: LINKED_AT,
  },
  messages: [
    {
      id: 1,
      guardian_element: null,
      kind: 'text',
      template_key: 'onboarding_energy_low',
      text: 'Communicatie-energie laag! Laad op door buiten te rennen.',
      clarity: 100,
      read_at: null,
      created_at: LINKED_AT,
    },
  ],
  device: { device_id: 'comm-1', name: 'Communicator', online: true, last_seen_at: LAST_SEEN_AT, mode: 'low_energy' },
}

/**
 * #2 on the way: the same quest, the alert closed ("Ik ga rennen!" is remembered per quest in localStorage) and the
 * message read. The action button shows the quest; "Neem je communicator mee naar buiten".
 */
export const consoleOnTheWay: Console = {
  ...consoleFirstQuest,
  messages: consoleFirstQuest.messages.map((message) => ({ ...message, read_at: '2026-11-07T15:01:00Z' })),
}

/** #2 waiting for the communicator (for sprint 6): out of reach, the last contact a while ago. */
export const consoleWaiting: Console = {
  ...consoleOnTheWay,
  meters: metersAtStart.map((meter) => (meter.key === 'connection' ? { ...meter, value: 'none' } : meter)),
  device: { ...consoleFirstQuest.device, online: false, last_seen_at: '2026-11-07T15:10:00Z' },
}

/** GET /console without a linked communicator (the admin before stroom D): "Nog geen communicator gekoppeld". */
export const consoleNotLinked: ApiErrorFixture = { status: 409, detail: 'Nog geen communicator gekoppeld' }

/** #11 with a play area: the places with distance and direction, no address or coordinates. */
export const playerMapReady: PlayerMap = {
  base_label: 'Jouw basis',
  places: [
    { number: 1, name: 'De grote eik', kind: 'tree', distance_m: 26.0, direction: 'N' },
    { number: 2, name: 'Schuur', kind: 'shed', distance_m: 18.4, direction: 'E' },
    { number: 3, name: 'Sloot', kind: 'water', distance_m: 32.5, direction: 'S' },
  ],
  overzij_color: 5,
}

/** GET /player-map without a polygon: "De kaart is nog niet klaar." */
export const playerMapNotReady: ApiErrorFixture = { status: 409, detail: 'De kaart is nog niet klaar' }

/** #9 block Koppeling: a communicator with code 3751, linked to the player, head grey (low energy). */
export const deviceLinked: Device = makeDevice({
  device_id: 'comm-1',
  name: 'Communicator',
  login_code: '3751',
  player_id: 1,
  mode: 'low_energy',
})

/** #9 block Koppeling: no code chosen yet ("Kies een code; zet hem onder de schroefdop"), not linked, red. */
export const deviceWithoutCode: Device = makeDevice({
  device_id: 'comm-1',
  name: 'Communicator',
  login_code: null,
  player_id: null,
  mode: 'unlinked',
})
