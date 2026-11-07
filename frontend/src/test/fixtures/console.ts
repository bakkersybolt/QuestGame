/**
 * The screens of the player (#2 Controlescherm, #11 Kaart) and the blocks of the admin (#8, #9 Koppeling) per
 * state, typed with `@/types`. The same state as `make_linked_player` in `backend/tests/factories.py`: right after
 * the first player login (Besluiten "Koppelen" and "Meters bij de start", sprint 5 build plan).
 */
import type { Console, ConsoleSync, Device, Meter, Player, PlayerMap, PlayerMessage, Quest } from '@/types'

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

/** Nothing of the log is coming in (the default; sprint 6). */
export const syncIdle: ConsoleSync = { receiving: false, chunks_pending: 0, last_chunk_at: null }

/** The first quest after linking (`make_linked_player`, ONBOARDING_QUEST_* in `quest_catalog.py`). */
export const firstQuest: Quest = {
  id: 1,
  source: 'onboarding',
  parent_quest_id: null,
  quest_type: 'run_intervals',
  params: { runs: 3, seconds: 20 },
  instruction: 'Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee.',
  energy_reward: 30,
  status: 'open',
  created_at: LINKED_AT,
}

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
  quest: firstQuest,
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
  sync: syncIdle,
  series: null,
  fully_charged: false,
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

// --- Sprint 6: the log comes in, partly done, first contact, the series and fully charged ------------------
// The same texts and numbers as `backend/app/services/quest_catalog.py` (ONBOARDING_SERIES, FIRST_CONTACT_*,
// FULLY_CHARGED_*, follow_up_instruction) and the scenarios in `backend/tests/fixtures/log_chunks/`.

/** Back home after the first outing; the communicator is sending its log (12 chunks so far). */
export const RECEIVING_AT = '2026-11-07T15:31:00Z'

/** #2 "Log komt binnen": the log of the outing is coming in (`sync.receiving`). */
export const consoleReceiving: Console = {
  ...consoleOnTheWay,
  sync: { receiving: true, chunks_pending: 12, last_chunk_at: RECEIVING_AT },
}

/** Read messages up to the first contact: the alert of the communicator itself. */
const readMessages: PlayerMessage[] = consoleOnTheWay.messages

/** 2 of 3 runs: +20 (round(30 x 2/3)) to 25%, and the follow-up for the missing run. */
export const followUpQuest: Quest = {
  id: 2,
  source: 'follow_up',
  parent_quest_id: 1,
  quest_type: 'run_intervals',
  params: { runs: 1, seconds: 20 },
  instruction: 'Nog 1 keer rennen! Ren nog 1 keer kort, 20 tellen.',
  energy_reward: 10,
  status: 'open',
  created_at: '2026-11-07T15:35:00Z',
}

/** #2 "Deels gehaald": energy 25, the follow-up quest open (with `parent_quest_id`). */
export const consolePartial: Console = {
  ...consoleOnTheWay,
  player: { ...playerOnboarded, comm_energy: 25 },
  quest: followUpQuest,
}

export const FIRST_CONTACT_AT = '2026-11-07T16:20:00Z'
export const FIRST_CONTACT_TEXT =
  'Nieuwe wachter… ben jij daar? De Grauwte heeft toegeslagen. De verbinding werkt niet goed. ' +
  'Laad je communicator helemaal op. Ik stuur snel een nieuw bericht.'

/** The half message of the buddy (clarity 45) and the video call that broke off (noise). */
export const firstContactMessages: PlayerMessage[] = [
  {
    id: 3,
    guardian_element: 'wind',
    kind: 'video',
    template_key: 'onboarding_first_contact_video',
    text: 'Beeldoproep van Wian… verbinding verbroken',
    clarity: 0,
    read_at: null,
    created_at: FIRST_CONTACT_AT,
  },
  {
    id: 2,
    guardian_element: 'wind',
    kind: 'text',
    template_key: 'onboarding_first_contact',
    text: FIRST_CONTACT_TEXT,
    clarity: 45,
    read_at: null,
    created_at: FIRST_CONTACT_AT,
  },
]

/** Step 1 of ONBOARDING_SERIES (after the first contact). */
export const seriesStep1Quest: Quest = {
  id: 3,
  source: 'onboarding',
  parent_quest_id: null,
  quest_type: 'be_outside',
  params: { minutes: 10 },
  instruction: 'Blijf 10 minuten buiten. Je communicator vangt dan meer signaal op.',
  energy_reward: 25,
  status: 'open',
  created_at: FIRST_CONTACT_AT,
}

/** The four guardians with the buddy (wind) revealed: name Wian, still offline (the flash is an animation). */
const guardiansWianRevealed: Console['guardians'] = consoleFirstQuest.guardians.map((guardian) =>
  guardian.element === 'wind' ? { ...guardian, name: 'Wian' } : guardian,
)

/** #2 "Eerste contact": energy 35, Wian revealed, the unread half message, step 1 of the series open. */
export const consoleFirstContact: Console = {
  ...consoleOnTheWay,
  player: { ...playerOnboarded, comm_energy: 35 },
  guardians: guardiansWianRevealed,
  quest: seriesStep1Quest,
  messages: [...firstContactMessages, ...readMessages],
  series: { step: 1, total: 3 },
}

/** From 50% the head is soft white (`connected`) and the connection is good. */
const metersConnected: Meter[] = metersAtStart.map((meter) =>
  meter.key === 'connection' ? { ...meter, value: 'good' } : meter,
)

/** #2 "Verder opladen", step 2 of the series: 10 minutes outside done (+25, 60%), stand still 30 s. */
export const consoleSeriesStep2: Console = {
  ...consoleFirstContact,
  player: { ...playerOnboarded, comm_energy: 60 },
  meters: metersConnected,
  quest: {
    id: 4,
    source: 'onboarding',
    parent_quest_id: null,
    quest_type: 'stand_still',
    params: { seconds: 30 },
    instruction: 'Sta 30 tellen helemaal stil. Dan kan de communicator Overzij beter horen.',
    energy_reward: 15,
    status: 'open',
    created_at: '2026-11-08T10:30:00Z',
  },
  messages: consoleFirstContact.messages.map((message) => ({ ...message, read_at: '2026-11-07T16:25:00Z' })),
  device: { ...consoleFirstQuest.device, mode: 'connected' },
  series: { step: 2, total: 3 },
}

export const FULLY_CHARGED_TEXT =
  'Nu hoor ik je goed! Ik ben Wian. Overzij is grijs geworden en wij wachters slapen bijna allemaal. ' +
  'Help jij ons de kleur terug te brengen? Ik vertel je snel meer.'

/** #2 "Volledig opgeladen": 100%, no quest, the clear message of Wian on top. */
export const consoleFullyCharged: Console = {
  ...consoleSeriesStep2,
  player: { ...playerOnboarded, comm_energy: 100 },
  quest: null,
  messages: [
    {
      id: 4,
      guardian_element: 'wind',
      kind: 'text',
      template_key: 'onboarding_fully_charged',
      text: FULLY_CHARGED_TEXT,
      clarity: 100,
      read_at: null,
      created_at: '2026-11-08T11:00:00Z',
    },
    ...consoleSeriesStep2.messages,
  ],
  series: null,
  fully_charged: true,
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
