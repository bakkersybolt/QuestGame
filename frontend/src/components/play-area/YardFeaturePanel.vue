<script setup lang="ts">
/**
 * Stap 2 Erf: the panel of the chosen yard feature. Kind (only kinds with the same geometry, the backend refuses
 * others), label, crown radius of a tree, "Nog controleren", "Vergrendeld" and delete. A locked feature keeps
 * its outline on the map and cannot be deleted until it is unlocked. Every change emits `update` with only the
 * changed field; the screen sends it and puts the answer back in `feature`.
 */
import { Lock, Trash, X } from '@lucide/vue'
import { computed, ref, useId, watch } from 'vue'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import {
  clampCrownRadius,
  CROWN_RADIUS_MAX_M,
  CROWN_RADIUS_MIN_M,
  kindsWithSameGeometry,
  YARD_LABEL_MAX,
  YARD_PALETTE,
  yardFeatureName,
} from '@/lib/yard'
import type { YardFeature, YardFeatureUpdate, YardKind } from '@/types'

const props = defineProps<{
  feature: YardFeature
  /** A request for this feature is running. */
  busy?: boolean
}>()

const emit = defineEmits<{
  update: [update: YardFeatureUpdate]
  delete: []
  close: []
}>()

const labelId = useId()
const crownId = useId()
const checkId = useId()
const lockId = useId()

const label = ref(props.feature.label ?? '')
const crown = ref(props.feature.crown_radius_m ?? 0)

watch(
  () => props.feature,
  (feature) => {
    label.value = feature.label ?? ''
    crown.value = feature.crown_radius_m ?? 0
  },
)

const kinds = computed(() => kindsWithSameGeometry(props.feature.kind))
const isTree = computed(() => props.feature.kind === 'tree')

function chooseKind(kind: YardKind): void {
  if (kind !== props.feature.kind) emit('update', { kind })
}

/** An empty label clears it (`label: null`); unchanged sends nothing. */
function saveLabel(): void {
  const next = label.value.trim().slice(0, YARD_LABEL_MAX) || null
  if (next !== props.feature.label) emit('update', { label: next })
}

function saveCrown(): void {
  const next = clampCrownRadius(Number(crown.value) || CROWN_RADIUS_MIN_M)
  crown.value = next
  if (next !== props.feature.crown_radius_m) emit('update', { crown_radius_m: next })
}
</script>

<template>
  <section class="bg-muted/50 flex flex-col gap-3 rounded-lg border p-3" data-testid="yard-feature-panel">
    <div class="flex items-center justify-between gap-2">
      <h3 class="flex items-center gap-2 font-semibold">
        <component :is="YARD_PALETTE[feature.kind].icon" class="size-4" aria-hidden="true" />
        {{ yardFeatureName(feature) }}
        <Lock v-if="feature.locked" class="text-muted-foreground size-3.5" aria-label="Vergrendeld" />
      </h3>
      <Button variant="ghost" size="icon" aria-label="Sluiten" data-testid="yard-feature-close" @click="emit('close')">
        <X aria-hidden="true" />
      </Button>
    </div>

    <div class="flex flex-col gap-1.5">
      <span class="text-sm font-medium">Soort</span>
      <div class="flex flex-wrap gap-1.5" role="radiogroup" aria-label="Soort">
        <Button
          v-for="kind in kinds"
          :key="kind"
          type="button"
          size="sm"
          role="radio"
          :aria-checked="kind === feature.kind"
          :variant="kind === feature.kind ? 'default' : 'outline'"
          :disabled="busy"
          :data-testid="`yard-feature-kind-${kind}`"
          @click="chooseKind(kind)"
        >
          {{ YARD_PALETTE[kind].label }}
        </Button>
      </div>
    </div>

    <div class="flex flex-col gap-1.5">
      <Label :for="labelId">Label</Label>
      <Input
        :id="labelId"
        v-model="label"
        :maxlength="YARD_LABEL_MAX"
        placeholder="Bijvoorbeeld: de grote eik"
        data-testid="yard-feature-label"
        @blur="saveLabel"
        @keydown.enter.prevent="saveLabel"
      />
    </div>

    <div v-if="isTree" class="flex flex-col gap-1.5">
      <Label :for="crownId">Kroonstraal (m)</Label>
      <Input
        :id="crownId"
        v-model.number="crown"
        type="number"
        :min="CROWN_RADIUS_MIN_M"
        :max="CROWN_RADIUS_MAX_M"
        step="0.5"
        data-testid="yard-feature-crown"
        @blur="saveCrown"
        @keydown.enter.prevent="saveCrown"
      />
      <p class="text-muted-foreground text-xs">Of sleep aan de rand van de boom (knop met het potlood).</p>
    </div>

    <div class="flex items-center justify-between gap-2">
      <Label :for="checkId">Nog controleren</Label>
      <Switch
        :id="checkId"
        :model-value="feature.needs_check"
        :disabled="busy"
        data-testid="yard-feature-needs-check"
        @update:model-value="emit('update', { needs_check: $event })"
      />
    </div>

    <div class="flex flex-col gap-1">
      <div class="flex items-center justify-between gap-2">
        <Label :for="lockId">Vergrendeld</Label>
        <Switch
          :id="lockId"
          :model-value="feature.locked"
          :disabled="busy"
          data-testid="yard-feature-locked"
          @update:model-value="emit('update', { locked: $event })"
        />
      </div>
      <p class="text-muted-foreground text-xs">
        {{
          feature.locked
            ? 'De vorm en plek liggen vast. Zet dit uit om ze aan te passen.'
            : 'Leg de vorm en plek vast, zodat je ze niet per ongeluk verschuift.'
        }}
      </p>
    </div>

    <Button
      variant="destructive"
      size="sm"
      :disabled="busy || feature.locked"
      data-testid="yard-feature-delete"
      @click="emit('delete')"
    >
      <Trash aria-hidden="true" />
      Verwijderen
    </Button>
  </section>
</template>
