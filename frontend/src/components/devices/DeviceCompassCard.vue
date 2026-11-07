<script setup lang="ts">
/**
 * #9 Apparaten, tab Overzicht, block Kompas (sprint 5b): the led ring as a compass needle.
 * - Stand: off / north / the target of the open quest (`PUT /devices/{id}/compass`); emits `updated` with the new
 *   compass state, the screen merges it into its device.
 * - The current target (`device.compass.target`), only known in the stand `quest`.
 * - Testopdracht: "Ga naar <plek>" for the linked player (`POST`/`DELETE /player/test-quest`); afterwards the device
 *   is fetched again so the target is right.
 * - "Kompas kalibreren": emits `command` with `calibrate_compass`; the screen sends it like its other commands.
 * - "Ring uitlijnen" (sprint 5b, phase 3b): emits `align_ring` `start`, then shows the explanation with "Vastleggen"
 *   (`confirm`) and "Annuleren" (`cancel`). The firmware cancels by itself after 120 s; so does this card.
 * - The latest heading and distance to the target (`reading`, kept up to date by the screen from telemetry and live).
 * - Live state of the part `compass` ("Kompas: gekalibreerd en uitgelijnd", from `device.components`, which the screen
 *   updates on every `components` message) and the outcome of calibrating or aligning (`compassLog`: the newest log
 *   line of the part `compass`; the firmware logs the outcome and publishes `components` again, sprint 5b phase 3c).
 */
import { toTypedSchema } from '@vee-validate/zod'
import { Check, Compass, Crosshair, Flag, Navigation, Square, X } from '@lucide/vue'
import { useForm } from 'vee-validate'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { z } from 'zod'

import FormAlert from '@/components/common/FormAlert.vue'
import { Button } from '@/components/ui/button'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { apiErrorMessage, useApiError, type ApiErrorMessages } from '@/composables/useApiError'
import { useFormFeedback } from '@/composables/useFormFeedback'
import { getDevice, setCompass } from '@/services/devices'
import { getPlayArea } from '@/services/playArea'
import { giveTestQuest, stopTestQuest } from '@/services/player'
import type { CompassMode, CompassState, Device, LogLevel, Place, TestQuestCreate } from '@/types'

/** Heading and distance to the target from the latest telemetry or live message; null = not in that message. */
export interface CompassReading {
  heading_deg: number | null
  target_distance_m: number | null
  at: string
}

/** A log line of the part `compass` (`component: "compass"`), as the screen receives it live. */
export interface CompassLog {
  at: string
  level: LogLevel
  msg: string
}

const props = withDefaults(
  defineProps<{
    device: Device
    reading: CompassReading | null
    /** True while the screen sends a command. */
    busy: boolean
    /** The newest log line of the part `compass` since the screen opened; null = none yet. */
    compassLog?: CompassLog | null
  }>(),
  { compassLog: null },
)
const emit = defineEmits<{
  updated: [compass: CompassState]
  command: [name: string, args: Record<string, unknown>]
}>()

const CALIBRATE_SECONDS = 20
/** Like the firmware: align_ring start without confirm or cancel ends after 120 s. */
const ALIGN_TIMEOUT_MS = 120_000
type AlignStep = 'start' | 'confirm' | 'cancel'
const RADIUS_MIN = 5
const RADIUS_MAX = 30
const RADIUS_DEFAULT = 10
const RADIUS_TEXT = `Kies een straal van ${RADIUS_MIN} tot ${RADIUS_MAX} m.`

const MODE_LABELS: Record<CompassMode, string> = {
  off: 'Uit',
  north: 'Noorden',
  quest: 'Doel van de opdracht',
}
const MODE_HINTS: Record<CompassMode, string> = {
  off: 'De ring toont de kleur van de kop.',
  north: 'Een ijsblauw licht wijst naar het noorden.',
  quest: 'Een gouden licht wijst naar de plek van de opdracht; in de buurt pulseert de ring groen.',
}
const MODES = Object.keys(MODE_LABELS) as CompassMode[]

/** Error code table (sprint 5b, "Stand na fase 1"): Dutch texts per status, never the backend `detail`. */
const MODE_MESSAGES: ApiErrorMessages = { 404: 'Dit apparaat bestaat niet meer.' }
const TEST_QUEST_MESSAGES: ApiErrorMessages = {
  404: 'Deze plek bestaat niet meer.',
  409: 'Er is geen communicator gekoppeld.',
}

const { showError } = useApiError()
const busy = ref<'mode' | 'stop' | null>(null)
const places = ref<Place[]>([])
const placesError = ref<string | null>(null)

const mode = computed(() => props.device.compass.mode)
const target = computed(() => props.device.compass.target)
const linked = computed(() => props.device.player_id != null)

function isCompassMode(value: unknown): value is CompassMode {
  return typeof value === 'string' && value in MODE_LABELS
}

async function setMode(value: unknown): Promise<void> {
  if (!isCompassMode(value) || value === mode.value) return
  busy.value = 'mode'
  try {
    const device = await setCompass(props.device.device_id, value)
    emit('updated', device.compass)
    toast.success(`Kompas: ${MODE_LABELS[value]}.`)
  } catch (error) {
    showError(error, 'De stand van het kompas kon niet worden opgeslagen.', MODE_MESSAGES)
  } finally {
    busy.value = null
  }
}

const form = useForm({
  validationSchema: toTypedSchema(
    z.object({
      place_id: z.number({ required_error: 'Kies een plek.', invalid_type_error: 'Kies een plek.' }),
      radius_m: z.coerce
        .number({ invalid_type_error: 'Vul een getal in.' })
        .int('Vul een heel getal in.')
        .min(RADIUS_MIN, RADIUS_TEXT)
        .max(RADIUS_MAX, RADIUS_TEXT),
    }),
  ),
  initialValues: { radius_m: RADIUS_DEFAULT },
})
const { formError, submit, showApiError, clearError } = useFormFeedback(form, {
  fallback: 'De testopdracht kon niet worden gegeven.',
  messages: TEST_QUEST_MESSAGES,
})

/** After giving or stopping a test quest the backend has a new target: fetch the device again. */
async function refreshCompass(): Promise<void> {
  try {
    emit('updated', (await getDevice(props.device.device_id)).compass)
  } catch (error) {
    showError(error, 'Het doel van het kompas kon niet worden bijgewerkt. Vernieuw de pagina.')
  }
}

const onGiveTestQuest = submit(async (values) => {
  const body: TestQuestCreate = { place_id: values.place_id, radius_m: values.radius_m }
  const quest = await giveTestQuest(body)
  toast.success(`Testopdracht gegeven: ${quest.instruction}`)
  await refreshCompass()
})

async function onStopTestQuest(): Promise<void> {
  busy.value = 'stop'
  clearError()
  try {
    await stopTestQuest()
    toast.success('Testopdracht gestopt.')
    await refreshCompass()
  } catch (error) {
    await showApiError(error, { fallback: 'De testopdracht kon niet worden gestopt.' })
  } finally {
    busy.value = null
  }
}

/** The places of the play area (the backend leaves out the dismissed ones). */
async function loadPlaces(): Promise<void> {
  try {
    places.value = (await getPlayArea()).places
    placesError.value = null
  } catch (error) {
    placesError.value = apiErrorMessage(error, 'De plekken konden niet worden geladen.')
  }
}

function calibrate(): void {
  emit('command', 'calibrate_compass', { seconds: CALIBRATE_SECONDS })
}

/** True between "Ring uitlijnen" and "Vastleggen"/"Annuleren" (or the time-out of the firmware). */
const aligning = ref(false)
let alignTimer: ReturnType<typeof setTimeout> | null = null

function stopAlignTimer(): void {
  if (alignTimer !== null) clearTimeout(alignTimer)
  alignTimer = null
}

function align(step: AlignStep): void {
  emit('command', 'align_ring', { step })
  stopAlignTimer()
  aligning.value = step === 'start'
  if (aligning.value) {
    alignTimer = setTimeout(() => {
      aligning.value = false
      alignTimer = null
    }, ALIGN_TIMEOUT_MS)
  }
}

onBeforeUnmount(stopAlignTimer)

/** States of a part (`component_states` in the contract) in Dutch, as on the card Onderdelen. */
const PART_STATES: Record<string, string> = {
  ok: 'werkt',
  missing: 'niet gevonden',
  error: 'fout',
  unchecked: 'niet gecontroleerd',
  disabled: 'uitgezet',
}

/** "Kompas: gekalibreerd en uitgelijnd" from the part `compass`; null before the first `components` message. */
const partText = computed(() => {
  const part = props.device.components?.compass
  if (!part) return null
  const detail = part.detail?.trim()
  if (part.state === 'ok') return `Kompas: ${detail || PART_STATES.ok}`
  const state = PART_STATES[part.state] ?? part.state
  return `Kompas: ${state}${detail ? ` (${detail})` : ''}`
})
const partOk = computed(() => props.device.components?.compass?.state === 'ok')

type OutcomeKind = 'success' | 'warning' | 'info'
interface Outcome {
  kind: OutcomeKind
  text: string
  at: string
}

/** The text after "<prefix>: " up to " (" or ";" (the reason in a log line of the firmware). */
function reason(msg: string): string {
  const rest = msg.slice(msg.indexOf(':') + 1).trim()
  return rest.split(/ \(|;/)[0]!.trim()
}

/**
 * The outcome of calibrating or aligning from a log line of the firmware (`firmware/src/compass.cpp`; the simulator
 * logs the same lines). Other lines of the compass give null.
 */
function outcomeOf(log: CompassLog): Outcome | null {
  const { msg, at } = log
  if (msg.startsWith('Kalibratie gestart')) {
    return { kind: 'info', text: 'Kalibratie loopt: draai de communicator in rondjes en achtjes.', at }
  }
  if (msg.startsWith('Kompas gekalibreerd')) {
    return { kind: 'success', text: 'Kalibratie gelukt: het kompas is gekalibreerd.', at }
  }
  if (msg.startsWith('Kalibratie verworpen')) {
    const why = reason(msg)
    return {
      kind: 'warning',
      text: `Kalibratie verworpen${why ? `: ${why}` : ''}. De vorige stand blijft. Probeer het opnieuw, verder van metaal.`,
      at,
    }
  }
  if (msg.startsWith('Ring uitgelijnd')) {
    return { kind: 'success', text: 'Ring uitgelijnd: de naald rekent nu met de stand van de ring.', at }
  }
  if (msg.startsWith('Uitlijnen niet vastgelegd')) {
    const why = reason(msg)
    return {
      kind: 'warning',
      text: `Uitlijnen niet vastgelegd${why ? `: ${why}` : ''}. Druk opnieuw op Vastleggen.`,
      at,
    }
  }
  if (msg.startsWith('Uitlijnen geannuleerd')) {
    return { kind: 'info', text: 'Uitlijnen geannuleerd: de vorige uitlijning blijft.', at }
  }
  return null
}

const outcome = ref<Outcome | null>(null)
const OUTCOME_CLASS: Record<OutcomeKind, string> = {
  success: 'border-success/40 text-success',
  warning: 'border-warning/40 text-warning',
  info: 'text-muted-foreground',
}

watch(
  () => props.compassLog,
  (log) => {
    const next = log ? outcomeOf(log) : null
    if (!next) return
    outcome.value = next
    if (next.kind === 'success') toast.success(next.text)
    if (next.kind === 'warning') toast.error(next.text)
    // The firmware ends aligning by itself after confirm or the time-out: follow it
    if (log && (log.msg.startsWith('Ring uitgelijnd') || log.msg.startsWith('Uitlijnen geannuleerd'))) {
      stopAlignTimer()
      aligning.value = false
    }
  },
)

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('nl-NL')
}

const headingText = computed(() =>
  props.reading?.heading_deg == null ? '–' : `${Math.round(props.reading.heading_deg)}°`,
)
const distanceText = computed(() =>
  props.reading?.target_distance_m == null ? '–' : `${props.reading.target_distance_m.toLocaleString('nl-NL')} m`,
)

const formDisabled = computed(() => !linked.value || busy.value !== null || form.isSubmitting.value)

onMounted(loadPlaces)
</script>

<template>
  <!-- Same block style as the other cards on Overzicht (DeviceLinkCard, DeviceComponentsCard). -->
  <section class="bg-card flex flex-col gap-4 rounded-xl border p-4" data-testid="device-compass">
    <div class="flex flex-col gap-1">
      <h2 class="text-lg font-semibold">Kompas</h2>
      <p class="text-muted-foreground text-sm">De led-ring van de communicator werkt als kompasnaald.</p>
      <p
        v-if="partText"
        class="text-sm font-semibold"
        :class="partOk ? '' : 'text-warning'"
        data-testid="compass-status"
        v-text="partText"
      />
    </div>

    <div class="grid gap-3 sm:grid-cols-2">
      <div class="flex flex-col gap-2">
        <Label for="compass-mode">Stand</Label>
        <Select :model-value="mode" :disabled="busy !== null" @update:model-value="setMode">
          <SelectTrigger id="compass-mode" class="w-full sm:w-64" data-testid="compass-mode">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem v-for="m in MODES" :key="m" :value="m" :data-testid="`compass-mode-${m}`">
              {{ MODE_LABELS[m] }}
            </SelectItem>
          </SelectContent>
        </Select>
        <p class="text-muted-foreground text-sm" data-testid="compass-mode-hint">{{ MODE_HINTS[mode] }}</p>
      </div>

      <div v-if="mode === 'quest'" class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
        <p class="text-muted-foreground text-sm">Huidig doel</p>
        <p v-if="target" class="flex items-center gap-2 font-semibold" data-testid="compass-target">
          <Flag class="text-highlight size-4 shrink-0" aria-hidden="true" />
          Wijst naar: {{ target.place_name }} (straal {{ target.radius_m }} m)
        </p>
        <p v-else class="text-muted-foreground text-sm font-semibold" data-testid="compass-no-target">
          Geen opdracht met een doel
        </p>
      </div>
    </div>

    <dl class="grid grid-cols-2 gap-3" data-testid="compass-reading">
      <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
        <dt class="text-muted-foreground text-sm">Koers</dt>
        <dd class="text-lg font-semibold" data-testid="compass-heading">{{ headingText }}</dd>
      </div>
      <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
        <dt class="text-muted-foreground text-sm">Afstand tot het doel</dt>
        <dd class="text-lg font-semibold" data-testid="compass-distance">{{ distanceText }}</dd>
      </div>
    </dl>
    <p class="text-muted-foreground -mt-2 text-xs" data-testid="compass-reading-at">
      <template v-if="reading">Gemeten om {{ formatTime(reading.at) }}</template>
      <template v-else>Nog geen koers ontvangen.</template>
    </p>

    <form class="flex flex-col gap-3" novalidate data-testid="test-quest-form" @submit.prevent="onGiveTestQuest">
      <div class="flex flex-col gap-1">
        <h3 class="font-semibold">Testopdracht</h3>
        <p class="text-muted-foreground text-sm">
          Geef de speler de opdracht "Ga naar …" om het kompas uit te proberen. Een open opdracht wordt dan afgebroken.
        </p>
      </div>
      <p v-if="!linked" class="text-warning text-sm font-semibold" data-testid="test-quest-unlinked">
        Koppel eerst een speler aan deze communicator; dan kun je een testopdracht geven.
      </p>
      <p v-if="placesError" class="text-destructive text-sm" data-testid="test-quest-places-error">
        {{ placesError }}
      </p>
      <p v-else-if="places.length === 0" class="text-muted-foreground text-sm" data-testid="test-quest-no-places">
        Er zijn nog geen plekken. Voeg ze toe onder Speelveld.
      </p>
      <div class="flex flex-wrap items-start gap-3">
        <FormField v-slot="{ componentField }" name="place_id">
          <FormItem class="w-full sm:w-64">
            <FormLabel>Plek</FormLabel>
            <Select v-bind="componentField" :disabled="formDisabled || places.length === 0">
              <FormControl>
                <SelectTrigger class="w-full" data-testid="test-quest-place">
                  <SelectValue placeholder="Kies een plek" />
                </SelectTrigger>
              </FormControl>
              <SelectContent>
                <SelectItem v-for="place in places" :key="place.id" :value="place.id">
                  {{ place.number != null ? `${place.number}. ` : '' }}{{ place.name }}
                </SelectItem>
              </SelectContent>
            </Select>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormField v-slot="{ componentField }" name="radius_m">
          <FormItem class="w-32">
            <FormLabel>Straal (m)</FormLabel>
            <FormControl>
              <Input
                v-bind="componentField"
                type="number"
                inputmode="numeric"
                :min="RADIUS_MIN"
                :max="RADIUS_MAX"
                data-testid="test-quest-radius"
                :disabled="formDisabled"
              />
            </FormControl>
            <FormMessage />
          </FormItem>
        </FormField>
      </div>
      <FormAlert v-if="formError" data-testid="test-quest-error"><span v-text="formError" /></FormAlert>
      <div class="flex flex-wrap gap-2">
        <Button type="submit" data-testid="test-quest-give" :disabled="formDisabled">
          <Crosshair aria-hidden="true" />
          <span v-text="form.isSubmitting.value ? 'Bezig…' : 'Testopdracht geven'" />
        </Button>
        <Button
          type="button"
          variant="outline"
          data-testid="test-quest-stop"
          :disabled="formDisabled"
          @click="onStopTestQuest"
        >
          <Square aria-hidden="true" />
          <span v-text="busy === 'stop' ? 'Bezig…' : 'Testopdracht stoppen'" />
        </Button>
      </div>
    </form>

    <p
      v-if="outcome"
      class="rounded-lg border p-3 text-sm font-semibold"
      :class="OUTCOME_CLASS[outcome.kind]"
      role="status"
      data-testid="compass-outcome"
    >
      {{ outcome.text }} <span class="text-muted-foreground font-normal">({{ formatTime(outcome.at) }})</span>
    </p>

    <div class="flex flex-col gap-2">
      <div>
        <Button
          variant="outline"
          data-testid="compass-calibrate"
          :disabled="busy !== null || props.busy"
          @click="calibrate"
        >
          <Compass aria-hidden="true" />
          Kompas kalibreren
        </Button>
      </div>
      <p class="text-muted-foreground text-sm">Draai de communicator 20 tellen in rondjes en achtjes.</p>
    </div>

    <div class="flex flex-col gap-2" data-testid="compass-align">
      <template v-if="!aligning">
        <div>
          <Button
            variant="outline"
            data-testid="compass-align-start"
            :disabled="busy !== null || props.busy"
            @click="align('start')"
          >
            <Navigation aria-hidden="true" />
            Ring uitlijnen
          </Button>
        </div>
        <p class="text-muted-foreground text-sm">
          Eén keer na het inbouwen: zo weet de communicator hoe de ring zit. Kalibreer eerst het kompas.
        </p>
      </template>
      <template v-else>
        <p class="font-semibold" data-testid="compass-align-instruction">
          Houd de communicator rechtop en draai tot de brandende led naar het noorden wijst (kompas van je telefoon).
          Druk dan op Vastleggen.
        </p>
        <div class="flex flex-wrap gap-2">
          <Button data-testid="compass-align-confirm" :disabled="props.busy" @click="align('confirm')">
            <Check aria-hidden="true" />
            Vastleggen
          </Button>
          <Button variant="outline" data-testid="compass-align-cancel" :disabled="props.busy" @click="align('cancel')">
            <X aria-hidden="true" />
            Annuleren
          </Button>
        </div>
        <p class="text-muted-foreground text-sm">Na 2 minuten zonder Vastleggen stopt het uitlijnen vanzelf.</p>
      </template>
    </div>
  </section>
</template>
