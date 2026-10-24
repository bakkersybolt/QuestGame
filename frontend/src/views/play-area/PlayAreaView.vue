<script setup lang="ts">
/**
 * #5 Speelveld (stroom A): search the address, draw the boundary, fetch places from OpenStreetMap and manage them
 * (on/off, rename, own places). Every action updates the screen with the answer of the backend.
 */
import { CloudDownload, Info, MapPinPlus, RotateCw, Save, SearchX, X } from '@lucide/vue'
import { computed, defineAsyncComponent, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'

import AddPlaceDialog from '@/components/play-area/AddPlaceDialog.vue'
import AddressSearch from '@/components/play-area/AddressSearch.vue'
import PlaceList from '@/components/play-area/PlaceList.vue'
import PlaceNameDialog from '@/components/play-area/PlaceNameDialog.vue'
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
import { PLAY_AREA_MESSAGES, usePlayArea } from '@/composables/usePlayArea'
import { placeCount, type LatLon } from '@/lib/places'
import type { GeoJsonPolygon, GeocodeResult, Place } from '@/types'

// Leaflet + Geoman are large: a chunk of their own, loaded while the play area loads.
const PlayAreaMap = defineAsyncComponent(() =>
  import('@/components/play-area/PlayAreaMap.vue').then((module) => module.default),
)

const {
  playArea,
  places,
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
} = usePlayArea()
const { showError } = useApiError()

/** A drawn or changed boundary that is not saved yet. */
const draftBoundary = ref<GeoJsonPolygon | null>(null)
const focus = ref<LatLon | null>(null)
const addingPlace = ref(false)
const newPlacePoint = ref<LatLon | null>(null)
const addDialogOpen = ref(false)
const renaming = ref<Place | null>(null)
const renameDialogOpen = ref(false)
const deleting = ref<Place | null>(null)
const deleteDialogOpen = ref(false)
const busyIds = ref<Set<number>>(new Set())

const center = computed<LatLon>(() => ({
  lat: playArea.value?.center_lat ?? 0,
  lon: playArea.value?.center_lon ?? 0,
}))

function setBusy(placeId: number, busy: boolean): void {
  const next = new Set(busyIds.value)
  if (busy) next.add(placeId)
  else next.delete(placeId)
  busyIds.value = next
}

function onSelectAddress(result: GeocodeResult): void {
  focus.value = { lat: result.lat, lon: result.lon }
}

async function onSave(): Promise<void> {
  if (!draftBoundary.value) return
  try {
    const { switchedOff } = await saveBoundary(draftBoundary.value)
    draftBoundary.value = null
    toast.success(
      switchedOff > 0
        ? `Speelveld opgeslagen. ${placeCount(switchedOff)} buiten de grens ${switchedOff === 1 ? 'is' : 'zijn'} uitgezet.`
        : 'Speelveld opgeslagen.',
    )
  } catch (error) {
    showError(error, 'Het speelveld kon niet worden opgeslagen.', PLAY_AREA_MESSAGES.save)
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
      <p class="text-muted-foreground">Het gebied buiten waarin de quests spelen, met de plekken die meedoen.</p>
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

    <template v-else-if="playArea">
      <AddressSearch class="max-w-xl" @select="onSelectAddress" />

      <Alert v-if="!hasBoundary" data-testid="play-area-no-boundary">
        <Info aria-hidden="true" />
        <AlertTitle>Teken eerst je speelveld</AlertTitle>
        <AlertDescription>
          Zoek je adres en klik op de knop met de veelhoek links op de kaart. Klik de hoeken van het gebied aan en klik
          op het eerste punt om de grens te sluiten. Kies daarna Opslaan.
        </AlertDescription>
      </Alert>

      <div class="flex flex-col gap-4 lg:flex-row">
        <section
          class="relative h-[60vh] min-h-80 flex-1 lg:h-[calc(100vh-14rem)]"
          aria-label="Kaart van het speelveld"
        >
          <PlayAreaMap
            :center="center"
            :boundary="playArea.boundary ?? null"
            :places="places"
            :focus="focus"
            :adding-place="addingPlace"
            @boundary-change="draftBoundary = $event"
            @map-click="onMapClick"
          />
        </section>

        <aside class="bg-card flex flex-col gap-4 rounded-xl border p-4 lg:w-96" aria-label="Plekken">
          <div class="flex flex-col gap-2">
            <Button v-if="draftBoundary" data-testid="play-area-save" :disabled="saving" @click="onSave">
              <Save aria-hidden="true" />
              {{ saving ? 'Opslaan…' : 'Opslaan' }}
            </Button>
            <Button
              variant="outline"
              data-testid="play-area-fetch-osm"
              :disabled="!hasBoundary || fetching"
              @click="onFetchOsm"
            >
              <CloudDownload aria-hidden="true" />
              {{ fetching ? 'Plekken ophalen…' : 'Plekken ophalen uit OpenStreetMap' }}
            </Button>
            <Button
              :variant="addingPlace ? 'secondary' : 'outline'"
              data-testid="play-area-add-place"
              :disabled="!hasBoundary"
              :aria-pressed="addingPlace"
              @click="toggleAddingPlace"
            >
              <component :is="addingPlace ? X : MapPinPlus" aria-hidden="true" />
              {{ addingPlace ? 'Stoppen met toevoegen' : 'Plek toevoegen' }}
            </Button>
            <p v-if="addingPlace" class="text-muted-foreground text-sm" data-testid="play-area-add-hint">
              Klik op de kaart waar de plek ligt.
            </p>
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
            <h2 class="text-lg font-semibold">Plekken</h2>
            <p
              v-if="places.length === 0 && !nothingFound"
              class="text-muted-foreground text-sm"
              data-testid="place-list-empty"
            >
              {{
                hasBoundary
                  ? 'Nog geen plekken. Haal ze op uit OpenStreetMap of voeg zelf een plek toe.'
                  : 'Plekken kun je toevoegen zodra je speelveld een grens heeft.'
              }}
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
        </aside>
      </div>
    </template>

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
