<script setup lang="ts">
/**
 * The targets of the play area in the order of the backend (numbered on distance, switched-off ones at the bottom):
 * number, kind icon, name, "17 m NW", source, "aangepast", on/off, edit (name or kind) and delete with confirmation.
 * Presentational: the view does the requests. "Voorstel maken" emits `refresh`; `refreshing` shows the wait state.
 */
import { LoaderCircle, Pencil, Sparkles, Trash2 } from '@lucide/vue'
import { ref } from 'vue'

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
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import { formatDistanceDirection } from '@/lib/compass'
import { canDelete, placeKindIcon, placeKindLabel, placeSourceLabel } from '@/lib/places'
import { cn } from '@/lib/utils'
import type { Place } from '@/types'

const props = withDefaults(
  defineProps<{
    places: Place[]
    /** Places with a request underway; their controls are disabled. */
    busyIds?: ReadonlySet<number>
    /** Show the "Voorstel maken" button (off by default, so the sprint-1 view keeps its own button). */
    showRefresh?: boolean
    /** "Voorstel maken" is running. */
    refreshing?: boolean
    /** Without a boundary there is nothing to propose: the list shows "Teken eerst je speelveld". */
    hasBoundary?: boolean
    /**
     * Sprint 2 behaviour: every target can be deleted (an OSM target is dismissed) after a confirmation in this list.
     * Off by default so the sprint-1 view keeps its own dialog (own places only, emit right away) until phase 3.
     */
    confirmDelete?: boolean
  }>(),
  { busyIds: undefined, showRefresh: false, refreshing: false, hasBoundary: true, confirmDelete: false },
)

const emit = defineEmits<{
  toggle: [place: Place, enabled: boolean]
  /** Edit name or kind (the view opens `TargetEditDialog`). */
  rename: [place: Place]
  /** Emitted after the user confirmed. */
  delete: [place: Place]
  refresh: []
}>()

const confirming = ref<Place | null>(null)
const confirmOpen = ref(false)

function askDelete(place: Place): void {
  if (!props.confirmDelete) {
    emit('delete', place)
    return
  }
  confirming.value = place
  confirmOpen.value = true
}

function onConfirmDelete(): void {
  if (confirming.value) emit('delete', confirming.value)
  confirmOpen.value = false
}

function isBusy(place: Place): boolean {
  return props.busyIds?.has(place.id) ?? false
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <div v-if="showRefresh && hasBoundary" class="flex flex-col gap-1">
      <Button data-testid="place-refresh" :disabled="refreshing" @click="emit('refresh')">
        <LoaderCircle v-if="refreshing" class="animate-spin" aria-hidden="true" />
        <Sparkles v-else aria-hidden="true" />
        {{ refreshing ? 'Voorstel maken…' : 'Voorstel maken' }}
      </Button>
      <p v-if="refreshing" class="text-muted-foreground text-xs" data-testid="place-refresh-wait">
        Dit kan tot een minuut duren.
      </p>
    </div>

    <p v-if="!hasBoundary" class="text-muted-foreground text-sm" data-testid="place-list-no-boundary">
      Teken eerst je speelveld.
    </p>
    <p v-else-if="places.length === 0" class="text-muted-foreground text-sm" data-testid="place-list-empty">
      Geen doelen gevonden; voeg zelf doelen toe.
    </p>

    <ul v-else class="flex flex-col divide-y" data-testid="place-list">
      <li
        v-for="place in places"
        :key="place.id"
        :data-testid="`place-row-${place.id}`"
        class="flex items-center gap-3 py-2"
      >
        <span
          :class="
            cn(
              'flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-bold tabular-nums',
              place.number !== null ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground',
            )
          "
          :data-testid="`place-number-${place.id}`"
          :aria-label="place.number !== null ? `Doel ${place.number}` : 'Uitgezet'"
        >
          {{ place.number ?? '–' }}
        </span>
        <component
          :is="placeKindIcon(place.kind)"
          :class="cn('size-4 shrink-0', place.enabled ? 'text-foreground' : 'text-muted-foreground')"
          aria-hidden="true"
        />
        <div class="min-w-0 flex-1">
          <p :class="cn('truncate font-medium', !place.enabled && 'text-muted-foreground')">{{ place.name }}</p>
          <p class="text-muted-foreground flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
            <span class="tabular-nums" :data-testid="`place-distance-${place.id}`">
              {{ formatDistanceDirection(place.distance_m, place.direction) }}
            </span>
            <span>{{ placeKindLabel(place.kind) }}</span>
            <Badge
              :variant="place.source === 'osm' ? 'secondary' : 'outline'"
              :data-testid="`place-source-${place.id}`"
            >
              {{ placeSourceLabel(place.source) }}
            </Badge>
            <Badge v-if="place.user_edited" variant="outline" :data-testid="`place-edited-${place.id}`">
              aangepast
            </Badge>
          </p>
        </div>
        <Button
          variant="ghost"
          size="icon-sm"
          :aria-label="`${place.name} wijzigen`"
          :data-testid="`place-rename-${place.id}`"
          :disabled="isBusy(place)"
          @click="emit('rename', place)"
        >
          <Pencil aria-hidden="true" />
        </Button>
        <Button
          variant="ghost"
          size="icon-sm"
          v-if="confirmDelete || canDelete(place)"
          :aria-label="`${place.name} verwijderen`"
          :data-testid="`place-delete-${place.id}`"
          :disabled="isBusy(place)"
          @click="askDelete(place)"
        >
          <Trash2 aria-hidden="true" />
        </Button>
        <Switch
          :model-value="place.enabled"
          :aria-label="place.enabled ? `${place.name} uitzetten` : `${place.name} aanzetten`"
          :data-testid="`place-toggle-${place.id}`"
          :disabled="isBusy(place)"
          @update:model-value="(value: boolean) => emit('toggle', place, value)"
        />
      </li>
    </ul>

    <AlertDialog v-model:open="confirmOpen">
      <AlertDialogContent data-testid="target-delete-dialog">
        <AlertDialogHeader>
          <AlertDialogTitle>{{ confirming?.name }} verwijderen?</AlertDialogTitle>
          <AlertDialogDescription>
            {{
              confirming?.source === 'osm'
                ? 'Dit doel komt uit OpenStreetMap. Het komt niet terug bij een nieuw voorstel.'
                : 'Dit eigen doel is daarna weg.'
            }}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Annuleren</AlertDialogCancel>
          <AlertDialogAction data-testid="target-delete-confirm" @click="onConfirmDelete">
            Verwijderen
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </div>
</template>
