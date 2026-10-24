<script setup lang="ts">
/**
 * Search an address (Nominatim via the backend) to move the map there. Searches after a pause in typing, from
 * 3 characters. Nothing is stored; a choice only emits `select`.
 */
import { LoaderCircle, MapPin, Search } from '@lucide/vue'
import { useDebounceFn } from '@vueuse/core'
import { ref } from 'vue'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { apiErrorMessage } from '@/composables/useApiError'
import { PLAY_AREA_MESSAGES } from '@/composables/usePlayArea'
import { geocode } from '@/services/playArea'
import type { GeocodeResult } from '@/types'

const MIN_QUERY_LENGTH = 3
const SEARCH_DEBOUNCE_MS = 400

const emit = defineEmits<{
  select: [result: GeocodeResult]
}>()

const query = ref('')
const results = ref<GeocodeResult[] | null>(null)
const searching = ref(false)
const error = ref<string | null>(null)
/** Only the answer to the last search counts; an older one that arrives later is ignored. */
let searchId = 0

async function search(q: string): Promise<void> {
  const id = ++searchId
  searching.value = true
  error.value = null
  try {
    const found = await geocode(q)
    if (id === searchId) results.value = found
  } catch (err) {
    if (id !== searchId) return
    results.value = null
    error.value = apiErrorMessage(err, 'Het adres kon niet worden gezocht.', PLAY_AREA_MESSAGES.geocode)
  } finally {
    if (id === searchId) searching.value = false
  }
}

const debouncedSearch = useDebounceFn(search, SEARCH_DEBOUNCE_MS)

function onInput(value: string | number): void {
  query.value = String(value)
  const q = query.value.trim()
  if (q.length < MIN_QUERY_LENGTH) {
    searchId++
    results.value = null
    error.value = null
    searching.value = false
    return
  }
  void debouncedSearch(q)
}

function choose(result: GeocodeResult): void {
  emit('select', result)
  results.value = null
}
</script>

<template>
  <div class="relative flex flex-col gap-1" data-testid="address-search">
    <label for="address-search-input" class="sr-only">Adres zoeken</label>
    <div class="relative">
      <Search class="text-muted-foreground absolute top-1/2 left-2.5 size-4 -translate-y-1/2" aria-hidden="true" />
      <Input
        id="address-search-input"
        type="search"
        class="pl-8"
        placeholder="Zoek je adres, bijvoorbeeld Dorpsstraat 1, Utrecht"
        autocomplete="off"
        data-testid="address-search-input"
        :model-value="query"
        @update:model-value="onInput"
      />
      <LoaderCircle
        v-if="searching"
        class="text-muted-foreground absolute top-1/2 right-2.5 size-4 -translate-y-1/2 animate-spin"
        aria-label="Zoeken…"
      />
    </div>
    <p v-if="error" class="text-destructive text-sm" data-testid="address-error" role="alert">{{ error }}</p>
    <p v-else-if="results && results.length === 0" class="text-muted-foreground text-sm" data-testid="address-empty">
      Geen adres gevonden. Probeer het met een plaatsnaam erbij.
    </p>
    <ul
      v-else-if="results"
      class="bg-popover text-popover-foreground absolute top-full right-0 left-0 z-20 mt-1 flex flex-col rounded-lg border p-1 shadow-md"
      data-testid="address-results"
    >
      <li v-for="(result, index) in results" :key="`${index}:${result.lat},${result.lon}`">
        <Button
          type="button"
          variant="ghost"
          class="h-auto w-full items-start justify-start py-1.5 text-left font-normal whitespace-normal"
          :data-testid="`address-result-${index}`"
          @click="choose(result)"
        >
          <MapPin class="text-muted-foreground mt-0.5 size-4 shrink-0" aria-hidden="true" />
          {{ result.display_name }}
        </Button>
      </li>
    </ul>
  </div>
</template>
