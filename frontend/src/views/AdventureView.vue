<script setup lang="ts">
/**
 * Temporary start screen on `/` (sprint 1): the adventure is coming soon. Sprint 2 turns it into #2 Avontuur with
 * the chapters of the story; until then the admin finds the play area setup here.
 */
import { Flame, MapPinned, Snowflake, Sparkles, TreePine } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { Button } from '@/components/ui/button'

/** The three quest elements, each in its own color (tokens `element-*`). */
const ELEMENTS = [
  { key: 'fire', label: 'Vuur', text: 'Rennen', icon: Flame, class: 'bg-element-fire text-element-fire-foreground' },
  { key: 'ice', label: 'IJs', text: 'Stilstaan', icon: Snowflake, class: 'bg-element-ice text-element-ice-foreground' },
  {
    key: 'nature',
    label: 'Natuur',
    text: 'Buiten zijn',
    icon: TreePine,
    class: 'bg-element-nature text-element-nature-foreground',
  },
]
</script>

<template>
  <div class="mx-auto flex max-w-3xl flex-col gap-6 py-2 md:py-6">
    <section
      data-testid="adventure-card"
      class="bg-card border-accent/60 relative flex flex-col items-center gap-5 overflow-hidden rounded-3xl border-2 px-6 py-10 text-center shadow-lg md:px-12 md:py-14"
    >
      <span
        class="bg-accent text-accent-foreground ring-accent/30 flex size-16 items-center justify-center rounded-full shadow-md ring-8"
      >
        <Sparkles class="size-8" aria-hidden="true" />
      </span>
      <p class="text-muted-foreground text-sm font-semibold tracking-widest uppercase">Hoofdstuk 1</p>
      <h1 class="font-heading text-highlight text-3xl font-bold tracking-wide md:text-5xl">Avontuur</h1>
      <p class="max-w-prose text-lg leading-relaxed">
        Je avontuur begint binnenkort. Straks krijg je hier je eerste quest, en die moet je buiten volbrengen.
      </p>
      <ul class="flex flex-wrap justify-center gap-3" aria-label="Soorten quests">
        <li
          v-for="element in ELEMENTS"
          :key="element.key"
          :class="[element.class, 'flex items-center gap-2 rounded-full px-4 py-2 text-sm font-bold shadow-sm']"
        >
          <component :is="element.icon" class="size-4" aria-hidden="true" />
          {{ element.label }} · {{ element.text }}
        </li>
      </ul>
    </section>

    <section class="bg-card border-border flex flex-col gap-3 rounded-2xl border p-5 sm:flex-row sm:items-center">
      <div class="flex-1">
        <h2 class="font-semibold">Voor de beheerder</h2>
        <p class="text-muted-foreground text-sm">Teken eerst het speelveld waarin de quests buiten spelen.</p>
      </div>
      <Button as-child variant="outline" class="h-10">
        <RouterLink :to="{ name: 'play-area' }" data-testid="adventure-play-area-link">
          <MapPinned aria-hidden="true" />
          Speelveld instellen
        </RouterLink>
      </Button>
    </section>
  </div>
</template>
