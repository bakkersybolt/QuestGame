<script setup lang="ts">
/**
 * The alert on #2 with the open quest ("Energie laag!" … "Ik ga rennen!"). The view decides when it is open and
 * remembers per quest that it was closed; `go` is the big button.
 */
import { BatteryLow, Footprints, Snowflake, Trees } from '@lucide/vue'
import { computed } from 'vue'

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import type { Quest } from '@/types'

const props = defineProps<{
  open: boolean
  quest: Quest
  /** The message of the communicator that goes with the quest; without it a standard text. */
  text: string | null
  lowEnergy: boolean
  /** Another title than "Energie laag!"/"Nieuwe opdracht", e.g. "Deels gehaald!" or "Verder opladen". */
  title?: string | null
}>()

const emit = defineEmits<{ go: [] }>()

interface QuestLook {
  button: string
  icon: typeof Footprints
  circle: string
}

/** Per quest type its element color (`design-rules.md`) and the words on the button. */
const RUN: QuestLook = {
  button: 'Ik ga rennen!',
  icon: Footprints,
  circle: 'bg-element-fire text-element-fire-foreground',
}
const LOOKS: Record<string, QuestLook> = {
  run_intervals: RUN,
  stand_still: { button: 'Ik ga stilstaan!', icon: Snowflake, circle: 'bg-element-ice text-element-ice-foreground' },
  be_outside: { button: 'Ik ga naar buiten!', icon: Trees, circle: 'bg-element-nature text-element-nature-foreground' },
}

const look = computed<QuestLook>(() => LOOKS[props.quest.quest_type] ?? RUN)
const title = computed(() => props.title ?? (props.lowEnergy ? 'Energie laag!' : 'Nieuwe opdracht'))
</script>

<template>
  <AlertDialog :open="open">
    <AlertDialogContent
      class="border-accent/60 w-[calc(100%-2rem)] gap-0 overflow-hidden rounded-2xl border-4 p-0 shadow-md sm:max-w-2xl data-[size=default]:max-w-2xl data-[size=default]:sm:max-w-2xl"
      data-testid="quest-alert"
    >
      <div class="bg-primary text-primary-foreground flex items-center gap-3 px-6 py-4">
        <BatteryLow v-if="lowEnergy" class="blink size-10" aria-hidden="true" />
        <AlertDialogTitle class="font-heading text-3xl font-black tracking-wide">{{ title }}</AlertDialogTitle>
      </div>
      <div class="flex flex-col gap-5 p-6 md:p-8">
        <AlertDialogDescription class="text-foreground text-2xl leading-snug font-extrabold">
          {{ text ?? 'Er is een nieuwe opdracht voor je.' }}
        </AlertDialogDescription>
        <div class="bg-muted border-accent/60 flex items-center gap-4 rounded-xl border-2 p-4">
          <span class="flex size-16 shrink-0 items-center justify-center rounded-full" :class="look.circle">
            <component :is="look.icon" class="size-9" aria-hidden="true" />
          </span>
          <p class="text-xl leading-snug" data-testid="quest-instruction">
            <strong>Opdracht:</strong> {{ quest.instruction }}
          </p>
        </div>
        <AlertDialogAction
          class="font-heading border-accent h-auto min-h-24 border-2 py-3 text-2xl font-black tracking-wide whitespace-normal shadow-md sm:text-3xl"
          data-testid="quest-go"
          @click="emit('go')"
        >
          {{ look.button }}
        </AlertDialogAction>
      </div>
    </AlertDialogContent>
  </AlertDialog>
</template>

<style scoped>
@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.3;
  }
}
.blink {
  animation: blink 1.1s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .blink {
    animation: none;
  }
}
</style>
