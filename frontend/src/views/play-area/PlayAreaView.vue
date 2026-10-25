<script setup lang="ts">
/**
 * #5 Speelveld (stroom A) in four steps (tabs): 1 Grenzen (address, base, polygon, circle), 2 Erf (yard features
 * on the aerial photo), 3 Doelen (targets) and 4 Kaart (the game map). Without a polygon steps 2–4 are off.
 * One map serves steps 1–3; stap 4 shows the game map of track D instead (placeholder until the integration).
 * Every action updates the screen with the answer of the backend.
 */
import { CloudDownload, ImageOff, Info, MapPinPlus, RotateCw, Save, SearchX, X } from '@lucide/vue'
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import { toast } from 'vue-sonner'

import AddPlaceDialog from '@/components/play-area/AddPlaceDialog.vue'
import AddressSearch from '@/components/play-area/AddressSearch.vue'
import BoundaryControls from '@/components/play-area/BoundaryControls.vue'
import PlaceList from '@/components/play-area/PlaceList.vue'
import PlaceNameDialog from '@/components/play-area/PlaceNameDialog.vue'
import YardFeaturePanel from '@/components/play-area/YardFeaturePanel.vue'
import YardPalette from '@/components/play-area/YardPalette.vue'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useApiError } from '@/composables/useApiError'
import { PLAY_AREA_MESSAGES, usePlayArea, type BoundaryChanges } from '@/composables/usePlayArea'
import { placeCount, type LatLon, type PlayAreaStep } from '@/lib/places'
import { AERIAL_UNAVAILABLE } from '@/lib/tiles'
import { yardFeatureName, yardLabel } from '@/lib/yard'
import { cn } from '@/lib/utils'
import type {
  GeoJsonPolygon,
  GeocodeResult,
  Place,
  YardFeature,
  YardFeatureCreate,
  YardFeatureUpdate,
  YardKind,
} from '@/types'

// Leaflet + Geoman are large: a chunk of their own, loaded while the play area loads.
const PlayAreaMap = defineAsyncComponent(() =>
  import('@/components/play-area/PlayAreaMap.vue').then((module) => module.default),
)
const YardEditor = defineAsyncComponent(() =>
  import('@/components/play-area/YardEditor.vue').then((module) => module.default),
)

const {
  playArea,
  places,
  yardFeatures,
  hasBoundary,
  loading,
  loadError,
  nothingFound,
  saving,
  fetching,
  load,
  saveBoundary,
  fetchOsm,
  addPlace,
  updatePlace,
  removePlace,
  movePlace,
  addYardFeature,
  updateYardFeature,
  removeYardFeature,
} = usePlayArea()
const { showError } = useApiError()

const STEPS: { value: PlayAreaStep; label: string }[] = [
  { value: 'boundary', label: 'Grenzen' },
  { value: 'yard', label: 'Erf' },
  { value: 'targets', label: 'Doelen' },
  { value: 'map', label: 'Kaart' },
]
const step = ref<PlayAreaStep>('boundary')

// --- Stap 1 Grenzen: changes that are not saved yet ------------------------------------------------------------
const draftBoundary = ref<GeoJsonPolygon | null>(null)
/** A new base (address chosen or marker dragged); undefined = unchanged. */
const draftBase = ref<LatLon | undefined>(undefined)
const draftAddress = ref<string | undefined>(undefined)
const radius = ref(50)
const margin = ref(10)
const focus = ref<LatLon | null>(null)

function resetDraft(): void {
  draftBoundary.value = null
  draftBase.value = undefined
  draftAddress.value = undefined
  radius.value = playArea.value?.radius_m ?? 50
  margin.value = playArea.value?.warning_margin_m ?? 10
}

watch(
  () => playArea.value?.id,
  () => resetDraft(),
)

const boundaryChanges = computed<BoundaryChanges>(() => {
  const saved = playArea.value
  const changes: BoundaryChanges = {}
  if (!saved) return changes
  if (draftBoundary.value) changes.boundary = draftBoundary.value
  if (draftBase.value) changes.base = draftBase.value
  if (draftAddress.value !== undefined) changes.address = draftAddress.value
  if (radius.value !== saved.radius_m) changes.radiusM = radius.value
  if (margin.value !== saved.warning_margin_m) changes.warningMarginM = margin.value
  return changes
})
/** "Opslaan" only shows with a change. */
const dirty = computed(() => Object.keys(boundaryChanges.value).length > 0)

const center = computed<LatLon>(() => ({
  lat: playArea.value?.center_lat ?? 0,
  lon: playArea.value?.center_lon ?? 0,
}))

/** The base on the map: a new one, or the saved one once there is a polygon or an address. */
const base = computed<LatLon | null>(() => {
  if (draftBase.value) return draftBase.value
  const saved = playArea.value
  if (!saved || (!saved.boundary && !saved.address)) return null
  return { lat: saved.base.lat, lon: saved.base.lon }
})

function onSelectAddress(result: GeocodeResult): void {
  const point = { lat: result.lat, lon: result.lon }
  focus.value = point
  draftBase.value = point
  draftAddress.value = result.display_name
}

async function onSave(): Promise<void> {
  if (!dirty.value) return
  try {
    const { switchedOff } = await saveBoundary(boundaryChanges.value)
    resetDraft()
    toast.success(
      switchedOff > 0
        ? `Speelveld opgeslagen. ${placeCount(switchedOff)} buiten de grens ${switchedOff === 1 ? 'is' : 'zijn'} uitgezet.`
        : 'Speelveld opgeslagen.',
    )
  } catch (error) {
    showError(error, 'Het speelveld kon niet worden opgeslagen.', PLAY_AREA_MESSAGES.save)
  }
}

// --- Stap 2 Erf ------------------------------------------------------------------------------------------------
const activeKind = ref<YardKind | null>(null)
const selectedYardId = ref<number | null>(null)
const yardBusy = ref(false)
const aerialUnavailable = ref(false)

const selectedYard = computed<YardFeature | null>(
  () => yardFeatures.value.find((feature) => feature.id === selectedYardId.value) ?? null,
)

watch(activeKind, (kind) => {
  if (kind) selectedYardId.value = null
})

watch(step, () => {
  activeKind.value = null
  addingPlace.value = false
})

async function onYardCreate(feature: YardFeatureCreate): Promise<void> {
  try {
    const created = await addYardFeature(feature)
    toast.success(`${yardLabel(created.kind)} toegevoegd`)
  } catch (error) {
    showError(error, 'Het onderdeel kon niet worden toegevoegd.', PLAY_AREA_MESSAGES.addYardFeature)
  }
}

async function onYardUpdate(featureId: number, update: YardFeatureUpdate): Promise<void> {
  yardBusy.value = true
  try {
    await updateYardFeature(featureId, update)
  } catch (error) {
    showError(error, 'Het onderdeel kon niet worden opgeslagen.', PLAY_AREA_MESSAGES.updateYardFeature)
  } finally {
    yardBusy.value = false
  }
}

async function onYardDelete(): Promise<void> {
  const feature = selectedYard.value
  if (!feature) return
  yardBusy.value = true
  try {
    await removeYardFeature(feature.id)
    selectedYardId.value = null
    toast.success(`‘${yardFeatureName(feature)}’ verwijderd`)
  } catch (error) {
    showError(error, 'Het onderdeel kon niet worden verwijderd.', PLAY_AREA_MESSAGES.deleteYardFeature)
  } finally {
    yardBusy.value = false
  }
}

// --- Stap 3 Doelen (the list and its dialogs move to track D's components in the integration) ------------------
const addingPlace = ref(false)
const newPlacePoint = ref<LatLon | null>(null)
const addDialogOpen = ref(false)
const renaming = ref<Place | null>(null)
const renameDialogOpen = ref(false)
const deleting = ref<Place | null>(null)
const deleteDialogOpen = ref(false)
const busyIds = ref<Set<number>>(new Set())

function setBusy(placeId: number, busy: boolean): void {
  const next = new Set(busyIds.value)
  if (busy) next.add(placeId)
  else next.delete(placeId)
  busyIds.value = next
}

/** A dragged target: the backend decides; outside the polygon it jumps back with the text of the error table. */
async function onPlaceMove(place: Place, point: LatLon): Promise<void> {
  setBusy(place.id, true)
  try {
    await movePlace(place.id, point)
  } catch (error) {
    showError(error, 'Het doel kon niet worden verplaatst.', PLAY_AREA_MESSAGES.movePlace)
  } finally {
    setBusy(place.id, false)
  }
}

async function onFetchOsm(): Promise<void> {
  try {
    const { added, places: all } = await fetchOsm()
    if (added > 0) toast.success(`${placeCount(added)} toegevoegd`)
    else if (all.length > 0) toast.info('Geen nieuwe plekken gevonden')
  } catch (error) {
    showError(error, 'De plekken konden niet worden opgehaald.', PLAY_AREA_MESSAGES.fetchOsm)
  }
}

function toggleAddingPlace(): void {
  addingPlace.value = !addingPlace.value
}

function onMapClick(point: LatLon): void {
  if (!addingPlace.value) return
  newPlacePoint.value = point
  addDialogOpen.value = true
}

async function saveNewPlace(name: string): Promise<void> {
  const point = newPlacePoint.value
  if (!point) return
  const created = await addPlace(name, point.lat, point.lon)
  addingPlace.value = false
  toast.success(`Plek ‘${created.name}’ toegevoegd`)
}

async function onToggle(place: Place, enabled: boolean): Promise<void> {
  setBusy(place.id, true)
  try {
    await updatePlace(place.id, { enabled })
  } catch (error) {
    showError(
      error,
      enabled ? 'De plek kon niet worden aangezet.' : 'De plek kon niet worden uitgezet.',
      enabled ? PLAY_AREA_MESSAGES.enablePlace : PLAY_AREA_MESSAGES.disablePlace,
    )
  } finally {
    setBusy(place.id, false)
  }
}

function onRename(place: Place): void {
  renaming.value = place
  renameDialogOpen.value = true
}

async function saveRename(name: string): Promise<void> {
  const place = renaming.value
  if (!place) return
  const updated = await updatePlace(place.id, { name })
  toast.success(`Plek hernoemd tot ‘${updated.name}’`)
}

function onDelete(place: Place): void {
  deleting.value = place
  deleteDialogOpen.value = true
}

async function confirmDelete(): Promise<void> {
  const place = deleting.value
  if (!place) return
  deleteDialogOpen.value = false
  setBusy(place.id, true)
  try {
    await removePlace(place.id)
    toast.success(`Plek ‘${place.name}’ verwijderd`)
  } catch (error) {
    showError(error, 'De plek kon niet worden verwijderd.', PLAY_AREA_MESSAGES.deletePlace)
  } finally {
    setBusy(place.id, false)
  }
}

onMounted(load)
</script>

<template>
  <div class="flex flex-col gap-4 py-2">
    <header class="flex flex-col gap-1">
      <h1 class="text-2xl font-bold">Speelveld</h1>
      <p class="text-muted-foreground">Het gebied buiten waarin de quests spelen, met het erf en de doelen.</p>
    </header>

    <div v-if="loading" class="flex flex-col gap-4 lg:flex-row" data-testid="play-area-loading">
      <Skeleton class="h-80 flex-1 lg:h-128" />
      <Skeleton class="h-64 lg:w-96" />
    </div>

    <Alert v-else-if="loadError" variant="destructive" data-testid="play-area-load-error">
      <Info aria-hidden="true" />
      <AlertTitle>Het speelveld is niet geladen</AlertTitle>
      <AlertDescription class="flex flex-col items-start gap-2">
        {{ loadError }}
        <Button variant="outline" size="sm" data-testid="play-area-retry" @click="load">
          <RotateCw aria-hidden="true" />
          Opnieuw
        </Button>
      </AlertDescription>
    </Alert>

    <TabsRoot v-else-if="playArea" v-model="step" class="flex flex-col gap-4">
      <TabsList
        class="bg-muted text-muted-foreground grid grid-cols-4 gap-1 rounded-lg p-1"
        aria-label="Stappen"
        data-testid="play-area-tabs"
      >
        <TabsTrigger
          v-for="(item, index) in STEPS"
          :key="item.value"
          :value="item.value"
          :disabled="index > 0 && !hasBoundary"
          :data-testid="`play-area-tab-${item.value}`"
          :class="
            cn(
              'rounded-md px-2 py-1.5 text-sm font-medium transition-colors',
              'data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow',
              'disabled:cursor-not-allowed disabled:opacity-50',
              'focus-visible:ring-ring focus-visible:ring-2 focus-visible:outline-none',
            )
          "
        >
          <span class="hidden sm:inline">{{ index + 1 }}. </span>{{ item.label }}
        </TabsTrigger>
      </TabsList>

      <Alert v-if="!hasBoundary" data-testid="play-area-no-boundary">
        <Info aria-hidden="true" />
        <AlertTitle>Teken eerst je speelveld</AlertTitle>
        <AlertDescription>
          Zoek je adres en klik op de knop met de veelhoek links op de kaart. Klik de hoeken van het gebied aan en klik
          op het eerste punt om de grens te sluiten. Kies daarna Opslaan. Daarna kun je het erf en de doelen maken.
        </AlertDescription>
      </Alert>

      <div class="flex flex-col gap-4 lg:flex-row">
        <section
          v-show="step !== 'map'"
          class="relative h-[60vh] min-h-80 flex-1 lg:h-[calc(100vh-16rem)]"
          aria-label="Kaart van het speelveld"
        >
          <PlayAreaMap
            :center="center"
            :boundary="playArea.boundary ?? null"
            :places="places"
            :focus="focus"
            :adding-place="addingPlace"
            :step="step"
            :base="base"
            :radius-m="radius"
            :warning-margin-m="margin"
            @boundary-change="draftBoundary = $event"
            @base-change="draftBase = $event"
            @map-click="onMapClick"
            @place-move="onPlaceMove"
            @aerial-unavailable="aerialUnavailable = true"
          >
            <YardEditor
              v-if="step === 'yard'"
              :features="yardFeatures"
              :active-kind="activeKind"
              :selected-id="selectedYardId"
              @create="onYardCreate"
              @update="onYardUpdate"
              @select="selectedYardId = $event"
            />
          </PlayAreaMap>
        </section>

        <TabsContent
          value="boundary"
          class="bg-card flex flex-col gap-4 rounded-xl border p-4 lg:w-96"
          data-testid="play-area-step-boundary"
        >
          <div class="flex flex-col gap-1">
            <h2 class="text-lg font-semibold">Grenzen</h2>
            <p class="text-muted-foreground text-sm">
              Je adres is de basis. De veelhoek is de grens van het spel; de cirkel is wat de controller meet.
            </p>
          </div>
          <AddressSearch @select="onSelectAddress" />
          <p v-if="draftAddress ?? playArea.address" class="text-sm" data-testid="play-area-address">
            Basis: {{ draftAddress ?? playArea.address }}
          </p>
          <BoundaryControls v-model:radius="radius" v-model:margin="margin" />
          <Button v-if="dirty" data-testid="play-area-save" :disabled="saving" @click="onSave">
            <Save aria-hidden="true" />
            {{ saving ? 'Opslaan…' : 'Opslaan' }}
          </Button>
        </TabsContent>

        <TabsContent
          value="yard"
          class="bg-card flex flex-col gap-4 rounded-xl border p-4 lg:w-96"
          data-testid="play-area-step-yard"
        >
          <div class="flex flex-col gap-1">
            <h2 class="text-lg font-semibold">Erf</h2>
            <p class="text-muted-foreground text-sm">
              Zet de onderdelen van het erf op de luchtfoto. Klik op een onderdeel om het aan te passen.
            </p>
          </div>
          <Alert v-if="aerialUnavailable" data-testid="aerial-unavailable">
            <ImageOff aria-hidden="true" />
            <AlertTitle>{{ AERIAL_UNAVAILABLE }}</AlertTitle>
            <AlertDescription>De kaart toont nu de gewone kaart van OpenStreetMap.</AlertDescription>
          </Alert>
          <YardFeaturePanel
            v-if="selectedYard"
            :feature="selectedYard"
            :busy="yardBusy"
            @update="onYardUpdate(selectedYard.id, $event)"
            @delete="onYardDelete"
            @close="selectedYardId = null"
          />
          <YardPalette v-model="activeKind" />
        </TabsContent>

        <TabsContent
          value="targets"
          class="bg-card flex flex-col gap-4 rounded-xl border p-4 lg:w-96"
          data-testid="play-area-step-targets"
        >
          <!-- Integration (fase 3): track D's PlaceList with "Voorstel maken" replaces this panel. -->
          <div class="flex flex-col gap-4" data-testid="targets-panel-slot">
            <div class="flex flex-col gap-2">
              <Button variant="outline" data-testid="play-area-fetch-osm" :disabled="fetching" @click="onFetchOsm">
                <CloudDownload aria-hidden="true" />
                {{ fetching ? 'Plekken ophalen…' : 'Plekken ophalen uit OpenStreetMap' }}
              </Button>
              <Button
                :variant="addingPlace ? 'secondary' : 'outline'"
                data-testid="play-area-add-place"
                :aria-pressed="addingPlace"
                @click="toggleAddingPlace"
              >
                <component :is="addingPlace ? X : MapPinPlus" aria-hidden="true" />
                {{ addingPlace ? 'Stoppen met toevoegen' : 'Plek toevoegen' }}
              </Button>
              <p v-if="addingPlace" class="text-muted-foreground text-sm" data-testid="play-area-add-hint">
                Klik op de kaart waar de plek ligt.
              </p>
              <p class="text-muted-foreground text-sm">Sleep een doel op de kaart om het te verplaatsen.</p>
            </div>

            <Alert v-if="nothingFound" data-testid="play-area-nothing-found">
              <SearchX aria-hidden="true" />
              <AlertTitle>Geen plekken gevonden; voeg zelf plekken toe</AlertTitle>
              <AlertDescription>
                OpenStreetMap kent geen speeltuinen, bankjes of bomen binnen je grens. Kies Plek toevoegen en klik op de
                kaart.
              </AlertDescription>
            </Alert>

            <div class="flex flex-col gap-1">
              <h2 class="text-lg font-semibold">Doelen</h2>
              <p
                v-if="places.length === 0 && !nothingFound"
                class="text-muted-foreground text-sm"
                data-testid="place-list-empty"
              >
                Nog geen plekken. Haal ze op uit OpenStreetMap of voeg zelf een plek toe.
              </p>
              <PlaceList
                v-else-if="places.length > 0"
                :places="places"
                :busy-ids="busyIds"
                @toggle="onToggle"
                @rename="onRename"
                @delete="onDelete"
              />
            </div>
          </div>
        </TabsContent>

        <TabsContent value="map" class="flex-1" data-testid="play-area-step-map">
          <!-- Integration (fase 3): track D's GameMapPanel goes here. -->
          <div
            class="bg-card text-muted-foreground flex min-h-80 items-center justify-center rounded-xl border p-4"
            data-testid="game-map-panel-slot"
          >
            De game-map komt hier.
          </div>
        </TabsContent>
      </div>
    </TabsRoot>

    <AddPlaceDialog v-model:open="addDialogOpen" :save="saveNewPlace" />

    <PlaceNameDialog
      v-model:open="renameDialogOpen"
      title="Plek hernoemen"
      description="De nieuwe naam kan in het verhaal en de quests voorkomen."
      submit-label="Opslaan"
      fallback="De plek kon niet worden hernoemd."
      :messages="PLAY_AREA_MESSAGES.renamePlace"
      :initial-name="renaming?.name ?? ''"
      :save="saveRename"
    />

    <AlertDialog v-model:open="deleteDialogOpen">
      <AlertDialogContent data-testid="place-delete-dialog">
        <AlertDialogHeader>
          <AlertDialogTitle>Plek verwijderen?</AlertDialogTitle>
          <AlertDialogDescription>
            ‘{{ deleting?.name }}’ verdwijnt uit je speelveld. Dit kun je niet ongedaan maken.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Annuleren</AlertDialogCancel>
          <AlertDialogAction variant="destructive" data-testid="place-delete-confirm" @click="confirmDelete">
            Verwijderen
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </div>
</template>
