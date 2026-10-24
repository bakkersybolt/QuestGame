<script setup lang="ts">
/** The places of the play area in the order of the backend: kind, source, on/off, rename and (own places) delete. */
import { Pencil, Trash2 } from '@lucide/vue'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import { canDelete, placeKindIcon, placeKindLabel, placeSourceLabel } from '@/lib/places'
import { cn } from '@/lib/utils'
import type { Place } from '@/types'

defineProps<{
  places: Place[]
  /** Places with a request underway; their controls are disabled. */
  busyIds?: ReadonlySet<number>
}>()

const emit = defineEmits<{
  toggle: [place: Place, enabled: boolean]
  rename: [place: Place]
  delete: [place: Place]
}>()
</script>

<template>
  <ul class="flex flex-col divide-y" data-testid="place-list">
    <li
      v-for="place in places"
      :key="place.id"
      :data-testid="`place-row-${place.id}`"
      class="flex items-center gap-3 py-2"
    >
      <span
        :class="
          cn(
            'flex size-8 shrink-0 items-center justify-center rounded-full',
            place.enabled ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground',
          )
        "
      >
        <component :is="placeKindIcon(place.kind)" class="size-4" aria-hidden="true" />
      </span>
      <div class="min-w-0 flex-1">
        <p :class="cn('truncate font-medium', !place.enabled && 'text-muted-foreground')">{{ place.name }}</p>
        <p class="text-muted-foreground flex items-center gap-2 text-xs">
          {{ placeKindLabel(place.kind) }}
          <Badge :variant="place.source === 'osm' ? 'secondary' : 'outline'" :data-testid="`place-source-${place.id}`">
            {{ placeSourceLabel(place.source) }}
          </Badge>
        </p>
      </div>
      <Button
        variant="ghost"
        size="icon-sm"
        :aria-label="`${place.name} hernoemen`"
        :data-testid="`place-rename-${place.id}`"
        :disabled="busyIds?.has(place.id)"
        @click="emit('rename', place)"
      >
        <Pencil aria-hidden="true" />
      </Button>
      <Button
        v-if="canDelete(place)"
        variant="ghost"
        size="icon-sm"
        :aria-label="`${place.name} verwijderen`"
        :data-testid="`place-delete-${place.id}`"
        :disabled="busyIds?.has(place.id)"
        @click="emit('delete', place)"
      >
        <Trash2 aria-hidden="true" />
      </Button>
      <Switch
        :model-value="place.enabled"
        :aria-label="place.enabled ? `${place.name} uitzetten` : `${place.name} aanzetten`"
        :data-testid="`place-toggle-${place.id}`"
        :disabled="busyIds?.has(place.id)"
        @update:model-value="(value: boolean) => emit('toggle', place, value)"
      />
    </li>
  </ul>
</template>
