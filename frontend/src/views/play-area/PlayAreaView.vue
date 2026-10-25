<script setup lang="ts">
/**
 * #5 Speelveld (stroom A) in four steps (tabs): 1 Grenzen (address, base, polygon, circle), 2 Erf (yard features
 * on the aerial photo), 3 Doelen (targets) and 4 Kaart (the game map). Without a polygon steps 2–4 are off.
 * One map serves steps 1–3; stap 4 shows the game map (SVG of the backend). Every action updates the screen with
 * the answer of the backend; after a change to targets, yard features or boundaries the game map is loaded again
 * the next time stap 4 opens.
 */
import { ImageOff, Info, MapPinPlus, RotateCw, Save, X } from '@lucide/vue'
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { computed, defineAsyncComponent, onMounted, ref, useTemplateRef, watch } from 'vue'
import { toast } from 'vue-sonner'

import AddPlaceDialog from '@/components/play-area/AddPlaceDialog.vue'
import AddressSearch from '@/components/play-area/AddressSearch.vue'
import BoundaryControls from '@/components/play-area/BoundaryControls.vue'
import GameMapPanel from '@/components/play-area/GameMapPanel.vue'
import MapContextMenu, { type MapMenuItem } from '@/components/play-area/MapContextMenu.vue'
import PlaceList from '@/components/play-area/PlaceList.vue'
import TargetEditDialog from '@/components/play-area/TargetEditDialog.vue'
import YardFeaturePanel from '@/components/play-area/YardFeaturePanel.vue'
import YardPalette from '@/components/play-area/YardPalette.vue'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useApiError } from '@/composables/useApiError'
import { PLAY_AREA_MESSAGES, usePlayArea, type BoundaryChanges } from '@/composables/usePlayArea'
import { usePlayfieldMap } from '@/composables/usePlayfieldMap'
import { useYardHistory } from '@/composables/useYardHistory'
import { useYardShortcuts } from '@/composables/useYardShortcuts'
import { placeCount, type LatLon, type PlayAreaStep } from '@/lib/places'
import { AERIAL_UNAVAILABLE } from '@/lib/tiles'
import {
  DEFAULT_CROWN_RADIUS_M,
  featureToCreate,
  geometryAnchor,
  moveGeometryTo,
  PASTE_OFFSET_DEG,
  pointsToGeometry,
  updateBefore,
  yardFeatureName,
  yardGeometryType,
  yardLabel,
  type YardContextMenuEvent,
} from '@/lib/yard'
import { featureMenuItems, mapMenuItems, modifierLabel } from '@/lib/yardMenu'
import { cn } from '@/lib/utils'
import type {
  GeoJsonPolygon,
  GeocodeResult,
  Place,
  PlaceKind,
  PlaceUpdate,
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
  saving,
  fetching,
  load,
  saveBoundary,
  refreshMap,
  addPlace,
  updatePlace,
  removePlace,
  movePlace,
  addYardFeature,
  updateYardFeature,
  removeYardFeature,
} = usePlayArea()
const { showError } = useApiError()
const gameMap = usePlayfieldMap()

/** The game map is out of date after a change; it loads again when stap 4 opens (or right away when it is open). */
const mapStale = ref(true)
function markMapStale(): void {
  mapStale.value = true
  if (step.value === 'map') void reloadMap()
}
async function reloadMap(): Promise<void> {
  mapStale.value = false
  await gameMap.reload()
}

async function onDownload(): Promise<void> {
  try {
    await gameMap.downloadPlayfield()
  } catch (error) {
    showError(error, 'playfield.json kon niet worden gedownload.', PLAY_AREA_MESSAGES.loadMap)
  }
}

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
    markMapStale()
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
const yardEditor = useTemplateRef<InstanceType<typeof YardEditor>>('yardEditor')
const modifier = modifierLabel()

const selectedYard = computed<YardFeature | null>(
  () => yardFeatures.value.find((feature) => feature.id === selectedYardId.value) ?? null,
)

watch(activeKind, (kind) => {
  if (kind) selectedYardId.value = null
})

watch(step, (next) => {
  activeKind.value = null
  addingPlace.value = false
  menu.value = null
  if (next === 'map' && mapStale.value) void reloadMap()
})

/**
 * Yard requests run one after the other: Ctrl+Z right after dragging first sends the drag (`flush`), then takes it
 * back. Every task handles its own errors.
 */
let yardQueue: Promise<unknown> = Promise.resolve()
function enqueue(task: () => Promise<void>): Promise<void> {
  const run = yardQueue.then(task)
  yardQueue = run.catch(() => undefined)
  return run
}

const history = useYardHistory({
  create: (feature) => addYardFeature(feature),
  update: (featureId, update) => updateYardFeature(featureId, update),
  remove: (featureId) => removeYardFeature(featureId),
})

function onYardCreate(feature: YardFeatureCreate, select = false): Promise<void> {
  return enqueue(async () => {
    try {
      const created = await addYardFeature(feature)
      history.record({ type: 'create', featureId: created.id })
      markMapStale()
      if (select) selectedYardId.value = created.id
      toast.success(`${yardLabel(created.kind)} toegevoegd`)
    } catch (error) {
      showError(error, 'Het onderdeel kon niet worden toegevoegd.', PLAY_AREA_MESSAGES.addYardFeature)
    }
  })
}

function onYardUpdate(featureId: number, update: YardFeatureUpdate): Promise<void> {
  return enqueue(async () => {
    const feature = yardFeatures.value.find((f) => f.id === featureId)
    const before = feature ? updateBefore(feature, update) : null
    yardBusy.value = true
    try {
      await updateYardFeature(featureId, update)
      if (before) history.record({ type: 'update', featureId, before })
      markMapStale()
    } catch (error) {
      showError(error, 'Het onderdeel kon niet worden opgeslagen.', PLAY_AREA_MESSAGES.updateYardFeature)
    } finally {
      yardBusy.value = false
    }
  })
}

/** A locked feature is not deleted: unlock it first. */
function onYardDelete(feature: YardFeature | null = selectedYard.value): Promise<void> {
  if (!feature || feature.locked) return Promise.resolve()
  return enqueue(async () => {
    yardBusy.value = true
    try {
      await removeYardFeature(feature.id)
      history.record({ type: 'delete', feature })
      markMapStale()
      if (selectedYardId.value === feature.id) selectedYardId.value = null
      toast.success(`‘${yardFeatureName(feature)}’ verwijderd`)
    } catch (error) {
      showError(error, 'Het onderdeel kon niet worden verwijderd.', PLAY_AREA_MESSAGES.deleteYardFeature)
    } finally {
      yardBusy.value = false
    }
  })
}

function toggleLock(feature: YardFeature | null = selectedYard.value): void {
  if (!feature) return
  if (!feature.locked) yardEditor.value?.stopEditing()
  void onYardUpdate(feature.id, { locked: !feature.locked })
  toast.info(feature.locked ? `‘${yardFeatureName(feature)}’ ontgrendeld` : `‘${yardFeatureName(feature)}’ vergrendeld`)
}

/** Ctrl+Z: while drawing the last point goes; otherwise the last saved change is taken back. */
function onUndo(): void {
  if (yardEditor.value?.undoDrawPoint()) return
  yardEditor.value?.flush()
  void enqueue(async () => {
    if (!history.canUndo.value) {
      toast.info('Er is niets om ongedaan te maken')
      return
    }
    yardBusy.value = true
    try {
      const change = await history.undo()
      markMapStale()
      if (change?.type === 'create' && selectedYardId.value === change.featureId) selectedYardId.value = null
      toast.info('Ongedaan gemaakt')
    } catch (error) {
      showError(error, 'Ongedaan maken is niet gelukt.', PLAY_AREA_MESSAGES.updateYardFeature)
    } finally {
      yardBusy.value = false
    }
  })
}

// Copy and paste: a copy of the feature, at the mouse (or a little next to the original), never locked.
const clipboard = ref<YardFeature | null>(null)
let pasteCount = 0

function onCopy(feature: YardFeature | null = selectedYard.value): void {
  if (!feature) return
  clipboard.value = feature
  pasteCount = 0
  toast.info(`‘${yardFeatureName(feature)}’ gekopieerd`)
}

function onPaste(at: LatLon | null = yardEditor.value?.pointer() ?? null): void {
  const source = clipboard.value
  if (!source) return
  let target = at
  if (!target) {
    pasteCount += 1
    const anchor = geometryAnchor(source.geometry)
    target = { lat: anchor.lat - PASTE_OFFSET_DEG * pasteCount, lon: anchor.lon + PASTE_OFFSET_DEG * pasteCount }
  }
  void onYardCreate(
    { ...featureToCreate(source), geometry: moveGeometryTo(source.geometry, target), locked: false },
    true,
  )
}

/** Esc: close the menu, stop drawing, stop reshaping or moving, and last deselect. */
function onEscape(): void {
  if (menu.value) menu.value = null
  else if (activeKind.value) activeKind.value = null
  else if (yardEditor.value?.stopEditing()) return
  else selectedYardId.value = null
}

useYardShortcuts(
  computed(() => step.value === 'yard'),
  {
    undo: onUndo,
    copy: () => onCopy(),
    paste: () => onPaste(),
    remove: () => void onYardDelete(),
    toggleLock: () => toggleLock(),
    escape: onEscape,
  },
)

// The right-click menu
const menu = ref<YardContextMenuEvent | null>(null)
const menuFeature = computed(() =>
  menu.value?.featureId != null ? (yardFeatures.value.find((f) => f.id === menu.value?.featureId) ?? null) : null,
)
const menuItems = computed<MapMenuItem[]>(() => {
  if (!menu.value) return []
  const feature = menuFeature.value
  if (feature) return featureMenuItems(feature, { shape: yardEditor.value?.shape ?? null, modifier })
  return mapMenuItems({
    canPaste: !!clipboard.value,
    canUndo: history.canUndo.value,
    globalMode: yardEditor.value?.globalMode ?? null,
    placing: !!activeKind.value,
    modifier,
  })
})

function onMenuSelect(id: string): void {
  const event = menu.value
  const feature = menuFeature.value
  if (!event) return
  if (feature) {
    if (id === 'edit' || id === 'move') yardEditor.value?.setShapeMode(feature.id, id)
    else if (id === 'lock') toggleLock(feature)
    else if (id === 'check') void onYardUpdate(feature.id, { needs_check: !feature.needs_check })
    else if (id === 'copy') onCopy(feature)
    else if (id === 'delete') void onYardDelete(feature)
    else if (id.startsWith('kind:')) void onYardUpdate(feature.id, { kind: id.slice(5) as YardKind })
    return
  }
  if (id === 'stop') activeKind.value = null
  else if (id === 'paste') onPaste(event.point)
  else if (id === 'undo') onUndo()
  else if (id === 'all-edit') yardEditor.value?.setGlobalMode('edit')
  else if (id === 'all-move') yardEditor.value?.setGlobalMode('move')
  else if (id.startsWith('add:')) {
    const kind = id.slice(4) as YardKind
    if (yardGeometryType(kind) === 'Point') {
      void onYardCreate({
        kind,
        geometry: pointsToGeometry('Point', [event.point]),
        crown_radius_m: kind === 'tree' ? DEFAULT_CROWN_RADIUS_M : undefined,
      })
    } else activeKind.value = kind
  }
}

// --- Stap 3 Doelen ------------------------------------------------------------------------------------------------
const addingPlace = ref(false)
const newPlacePoint = ref<LatLon | null>(null)
const addDialogOpen = ref(false)
const editing = ref<Place | null>(null)
const editDialogOpen = ref(false)
const busyIds = ref<Set<number>>(new Set())
/** Renaming and changing the kind share one dialog; both rows of the error table have the same texts. */
const EDIT_MESSAGES = { ...PLAY_AREA_MESSAGES.renamePlace, ...PLAY_AREA_MESSAGES.changePlaceKind }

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
    markMapStale()
  } catch (error) {
    showError(error, 'Het doel kon niet worden verplaatst.', PLAY_AREA_MESSAGES.movePlace)
  } finally {
    setBusy(place.id, false)
  }
}

/** "Voorstel maken": OSM around the base, merged into the targets. */
async function onRefresh(): Promise<void> {
  try {
    const { added } = await refreshMap()
    markMapStale()
    if (added > 0) toast.success(`${placeCount(added)} toegevoegd`)
    else toast.info('Geen nieuwe plekken gevonden')
  } catch (error) {
    showError(error, 'Het voorstel kon niet worden gemaakt.', PLAY_AREA_MESSAGES.refreshMap)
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

async function saveNewPlace(name: string, kind: PlaceKind): Promise<void> {
  const point = newPlacePoint.value
  if (!point) return
  const created = await addPlace(name, point.lat, point.lon, kind)
  addingPlace.value = false
  markMapStale()
  toast.success(`Plek ‘${created.name}’ toegevoegd`)
}

async function onToggle(place: Place, enabled: boolean): Promise<void> {
  setBusy(place.id, true)
  try {
    await updatePlace(place.id, { enabled })
    markMapStale()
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

function onEdit(place: Place): void {
  editing.value = place
  editDialogOpen.value = true
}

async function saveEdit(place: Place, update: PlaceUpdate): Promise<void> {
  const updated = await updatePlace(place.id, update)
  markMapStale()
  toast.success(update.name ? `Plek hernoemd tot ‘${updated.name}’` : `‘${updated.name}’ gewijzigd`)
}

/** PlaceList asked for confirmation already; an OSM target is dismissed by the backend. */
async function onDelete(place: Place): Promise<void> {
  setBusy(place.id, true)
  try {
    await removePlace(place.id)
    markMapStale()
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
            <!-- Stap 2 edits the yard; stap 3 shows it as the overlay "Erf" (new instance per step). -->
            <YardEditor
              v-if="step === 'yard' || step === 'targets'"
              :key="step"
              ref="yardEditor"
              :features="yardFeatures"
              :enabled="step === 'yard'"
              :active-kind="activeKind"
              :selected-id="selectedYardId"
              @create="onYardCreate($event)"
              @update="onYardUpdate"
              @select="selectedYardId = $event"
              @context-menu="menu = $event"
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
              Zet de onderdelen van het erf op de luchtfoto. Klik op een onderdeel om het aan te passen, of klik met de
              rechtermuisknop voor alle functies.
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
            @delete="onYardDelete()"
            @close="selectedYardId = null"
          />
          <YardPalette v-model="activeKind" />
          <p class="text-muted-foreground text-xs" data-testid="yard-shortcuts">
            Toetsen: {{ modifier }}+Z ongedaan maken · {{ modifier }}+C kopiëren · {{ modifier }}+V plakken · L
            vergrendelen · Del verwijderen · Esc stoppen
          </p>
        </TabsContent>

        <TabsContent
          value="targets"
          class="bg-card flex flex-col gap-4 rounded-xl border p-4 lg:w-96"
          data-testid="play-area-step-targets"
        >
          <div class="flex flex-col gap-1">
            <h2 class="text-lg font-semibold">Doelen</h2>
            <p class="text-muted-foreground text-sm">
              Maak een voorstel uit OpenStreetMap en pas het aan. Sleep een doel op de kaart om het te verplaatsen. Het
              erf zet je aan of uit met de laag ‘Erf’ in de lagenknop rechtsboven op de kaart.
            </p>
          </div>
          <Button
            :variant="addingPlace ? 'secondary' : 'outline'"
            data-testid="play-area-add-place"
            :aria-pressed="addingPlace"
            @click="toggleAddingPlace"
          >
            <component :is="addingPlace ? X : MapPinPlus" aria-hidden="true" />
            {{ addingPlace ? 'Stoppen met toevoegen' : 'Doel toevoegen' }}
          </Button>
          <p v-if="addingPlace" class="text-muted-foreground text-sm" data-testid="play-area-add-hint">
            Klik op de kaart waar het doel ligt.
          </p>
          <PlaceList
            :places="places"
            :busy-ids="busyIds"
            show-refresh
            confirm-delete
            :refreshing="fetching"
            :has-boundary="hasBoundary"
            @refresh="onRefresh"
            @toggle="onToggle"
            @rename="onEdit"
            @delete="onDelete"
          />
        </TabsContent>

        <TabsContent value="map" class="flex-1" data-testid="play-area-step-map">
          <GameMapPanel
            :play-area="playArea"
            :svg="gameMap.svg.value"
            :loading="gameMap.loading.value"
            :error="gameMap.error.value"
            :downloading="gameMap.downloading.value"
            @download="onDownload"
            @retry="reloadMap"
          />
        </TabsContent>
      </div>
    </TabsRoot>

    <MapContextMenu
      :position="menu"
      :title="menuFeature ? yardFeatureName(menuFeature) : 'Erf'"
      :items="menuItems"
      @select="onMenuSelect"
      @close="menu = null"
    />

    <AddPlaceDialog v-model:open="addDialogOpen" :save="saveNewPlace" />

    <TargetEditDialog v-model:open="editDialogOpen" :place="editing" :messages="EDIT_MESSAGES" :save="saveEdit" />
  </div>
</template>
