<script setup lang="ts">
/**
 * "Berichten" on #2: newest first (the backend sends them that way), with ▒ for what did not come through
 * (`garbleMessage`, deterministic on the message id) and the caption "bericht half doorgekomen". A video message
 * (the call of the first contact) shows its text as is, with a camera icon. Panel style: a terminal with amber
 * letters (sketch 3b).
 */
import { VideoOff } from '@lucide/vue'

import type { Console } from '@/types'

import { garbleMessage, isGarbled, messageSender } from './consoleDisplay'

defineProps<{ messages: Console['messages']; guardians: Console['guardians'] }>()
</script>

<template>
  <section class="panel-bezel flex min-h-44 flex-1 flex-col" data-testid="console-messages" aria-label="Berichten">
    <div class="panel-glass panel-screen-amber flex min-h-0 flex-1 flex-col px-4 py-2.5 text-xl leading-snug">
      <p
        v-if="messages.length === 0"
        class="panel-screen-amber-dim flex flex-1 items-center justify-center"
        data-testid="console-no-messages"
      >
        Nog geen berichten
      </p>
      <ol v-else class="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto pr-1">
        <li
          v-for="message in messages"
          :key="message.id"
          class="flex flex-col"
          :data-testid="`message-${message.id}`"
          :data-read="message.read_at !== null"
        >
          <p class="panel-screen-amber-dim text-base uppercase">
            {{
              '> Bericht van: ' +
              messageSender(message, guardians) +
              (message.kind === 'video' ? ' · beeldoproep' : isGarbled(message) ? ' · bericht half doorgekomen' : '')
            }}
          </p>
          <p v-if="message.kind === 'video'" class="flex items-center gap-2" data-kind="video">
            <VideoOff class="size-5 shrink-0" aria-hidden="true" />
            {{ message.text }}
          </p>
          <p v-else>
            <template v-for="(part, index) in garbleMessage(message.text, message.clarity, message.id)" :key="index">
              <span v-if="part.hidden" class="panel-screen-amber-dim" aria-hidden="true">{{
                '▒'.repeat(part.text.length)
              }}</span>
              <template v-else>{{ part.text }}</template>
            </template>
          </p>
        </li>
      </ol>
    </div>
  </section>
</template>
