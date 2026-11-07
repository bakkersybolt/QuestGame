<script setup lang="ts">
/**
 * "Berichten" on #2: newest first (the backend sends them that way), with ▒ for what did not come through
 * (`garbleMessage`, deterministic on the message id) and the caption "bericht half doorgekomen". A video message
 * (the call of the first contact) shows its text as is, with a camera icon.
 */
import { VideoOff } from '@lucide/vue'

import type { Console } from '@/types'

import { garbleMessage, isGarbled, messageSender } from './consoleDisplay'

defineProps<{ messages: Console['messages']; guardians: Console['guardians'] }>()
</script>

<template>
  <section
    class="bg-card border-accent/60 flex min-h-40 flex-1 flex-col gap-2 rounded-2xl border-2 px-5 py-3"
    data-testid="console-messages"
  >
    <h2 class="font-heading text-highlight text-xl font-black tracking-wide">Berichten</h2>
    <p
      v-if="messages.length === 0"
      class="text-muted-foreground flex flex-1 items-center justify-center text-lg"
      data-testid="console-no-messages"
    >
      Nog geen berichten
    </p>
    <ol v-else class="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto pr-1">
      <li
        v-for="message in messages"
        :key="message.id"
        class="flex flex-col gap-0.5"
        :data-testid="`message-${message.id}`"
        :data-read="message.read_at !== null"
      >
        <p
          v-if="message.kind === 'video'"
          class="text-muted-foreground flex items-center gap-2 text-lg leading-relaxed font-bold"
          data-kind="video"
        >
          <VideoOff class="size-5 shrink-0" aria-hidden="true" />
          {{ message.text }}
        </p>
        <p v-else class="text-lg leading-relaxed font-bold">
          <template v-for="(part, index) in garbleMessage(message.text, message.clarity, message.id)" :key="index">
            <span v-if="part.hidden" class="text-muted-foreground" aria-hidden="true">{{
              '▒'.repeat(part.text.length)
            }}</span>
            <template v-else>{{ part.text }}</template>
          </template>
        </p>
        <p class="text-muted-foreground text-sm">
          {{
            messageSender(message, guardians) +
            (message.kind === 'video' ? ' · beeldoproep' : isGarbled(message) ? ' · bericht half doorgekomen' : '')
          }}
        </p>
      </li>
    </ol>
  </section>
</template>
