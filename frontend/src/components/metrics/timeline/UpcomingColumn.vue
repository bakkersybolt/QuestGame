<script setup lang="ts">
/**
 * #12 Metingen, the column "Hierna" (sprint 6b, track D): the quests that come next have no time yet, so they
 * stand in order next to "nu", with the energy they give.
 */
import { questTypeLabel } from '@/components/outings/outingDisplay'
import type { UpcomingQuest } from '@/types'

defineProps<{ quests: UpcomingQuest[] }>()
</script>

<template>
  <aside class="flex flex-col gap-2" aria-labelledby="upcoming-title" data-testid="upcoming-column">
    <h3 id="upcoming-title" class="text-sm font-bold">Hierna</h3>
    <p v-if="quests.length === 0" class="text-muted-foreground text-xs" data-testid="upcoming-empty">
      Er staan geen opdrachten klaar.
    </p>
    <ol v-else class="flex flex-col gap-2">
      <li
        v-for="(quest, index) in quests"
        :key="index"
        class="rounded-lg border-2 border-dashed p-2 text-sm"
        data-testid="upcoming-quest"
      >
        <div class="flex items-baseline justify-between gap-2">
          <span class="font-semibold">{{ index + 1 }}. {{ questTypeLabel(quest.quest_type) }}</span>
          <span class="text-highlight font-bold tabular-nums">+{{ quest.reward }}%</span>
        </div>
        <p class="text-muted-foreground text-xs">{{ quest.instruction }}</p>
      </li>
    </ol>
  </aside>
</template>
