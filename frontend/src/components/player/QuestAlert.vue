<script setup lang="ts">
/**
 * The alert on #2 with the open quest ("Energie laag!" … "Ik ga rennen!"). The view decides when it is open and
 * remembers per quest that it was closed; `go` is the big button. Panel style: a metal plate with the message on an
 * amber terminal and the big red main key.
 */
import { Footprints, Snowflake, Trees } from '@lucide/vue'
import { computed } from 'vue'

import { AlertDialogAction } from 'reka-ui'

import { AlertDialog, AlertDialogContent, AlertDialogDescription, AlertDialogTitle } from '@/components/ui/alert-dialog'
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
      class="w-[calc(100%-2rem)] gap-0 border-0 bg-transparent p-0 shadow-none ring-0 sm:max-w-2xl data-[size=default]:max-w-2xl data-[size=default]:sm:max-w-2xl"
      data-testid="quest-alert"
    >
      <div class="panel-plate">
        <span class="panel-screw top-2 left-2" aria-hidden="true" />
        <span class="panel-screw top-2 right-2" aria-hidden="true" />
        <span class="panel-screw bottom-2 left-2" aria-hidden="true" />
        <span class="panel-screw right-2 bottom-2" aria-hidden="true" />
        <div class="relative flex flex-col gap-5 p-6 md:p-8">
          <div class="flex items-center gap-3">
            <span
              class="panel-lamp"
              :class="lowEnergy ? 'panel-lamp-amber panel-blink' : 'panel-lamp-gold'"
              aria-hidden="true"
            />
            <AlertDialogTitle class="panel-label text-4xl leading-none">{{ title }}</AlertDialogTitle>
          </div>
          <div class="panel-bezel">
            <AlertDialogDescription class="panel-glass panel-screen-amber px-5 py-4 text-2xl leading-snug">
              {{ text ?? 'Er is een nieuwe opdracht voor je.' }}
            </AlertDialogDescription>
          </div>
          <div class="flex items-center gap-4">
            <span class="flex size-16 shrink-0 items-center justify-center rounded-full shadow-md" :class="look.circle">
              <component :is="look.icon" class="size-9" aria-hidden="true" />
            </span>
            <p class="panel-label text-2xl leading-snug normal-case" data-testid="quest-instruction">
              <strong>Opdracht:</strong> {{ quest.instruction }}
            </p>
          </div>
          <AlertDialogAction
            class="panel-key panel-key-main min-h-24 py-3 text-3xl whitespace-normal sm:text-4xl"
            data-testid="quest-go"
            @click="emit('go')"
          >
            {{ look.button }}
          </AlertDialogAction>
        </div>
      </div>
    </AlertDialogContent>
  </AlertDialog>
</template>
