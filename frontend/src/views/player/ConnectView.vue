<script setup lang="ts">
/**
 * #10 Communicator verbinden (`/c/:deviceId`, the QR code on the communicator): the child taps the code of 4
 * digits under the screw cap on the own keypad (also with the keyboard) and connects. Error code table (sprint 5):
 * a wrong code (401) shakes the boxes and empties them, without text; 404 and 429 show the Dutch text of the
 * table (the screen passes it itself, Besluit "Foutteksten"); success → #2.
 * Panel style (sketch 1b): only the keypad on a metal plate, with the digits in a green display.
 */
import { Check, Delete } from '@lucide/vue'
import { useEventListener } from '@vueuse/core'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import MetalPlate from '@/components/player/MetalPlate.vue'
import { apiErrorMessage, apiErrorStatus } from '@/composables/useApiError'
import { useAuthStore } from '@/stores/auth'

const CODE_LENGTH = 4
/** Error code table, `POST /auth/player-login` (the same texts as the backend constants in `auth.py`). */
const PLAYER_LOGIN_MESSAGES = {
  404: 'Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart.',
  429: 'Wacht even en probeer het opnieuw',
} as const
const SHAKE_MS = 500

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const deviceId = computed(() => String(route.params.deviceId ?? ''))
const digits = ref<string[]>([])
const busy = ref(false)
const shaking = ref(false)
const error = ref<string | null>(null)

const complete = computed(() => digits.value.length === CODE_LENGTH)

function press(digit: string): void {
  if (busy.value || digits.value.length >= CODE_LENGTH) return
  error.value = null
  digits.value = [...digits.value, digit]
}

function erase(): void {
  if (busy.value) return
  digits.value = digits.value.slice(0, -1)
}

function shake(): void {
  shaking.value = true
  setTimeout(() => {
    shaking.value = false
  }, SHAKE_MS)
}

async function connect(): Promise<void> {
  if (!complete.value || busy.value) return
  busy.value = true
  error.value = null
  try {
    await auth.playerLogin(deviceId.value, digits.value.join(''))
    await router.push({ name: 'console' })
  } catch (err) {
    digits.value = []
    if (apiErrorStatus(err) === 401) shake()
    else error.value = apiErrorMessage(err, 'Verbinden lukte niet.', PLAYER_LOGIN_MESSAGES)
  } finally {
    busy.value = false
  }
}

// A keyboard works too (laptop): digits, Backspace and Enter.
useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  if (/^[0-9]$/.test(event.key)) press(event.key)
  else if (event.key === 'Backspace') erase()
  else if (event.key === 'Enter') void connect()
  else return
  event.preventDefault()
})

const KEYS = ['1', '2', '3', '4', '5', '6', '7', '8', '9'] as const
</script>

<template>
  <section data-testid="connect-view" class="panel-scene flex min-h-dvh w-full items-center justify-center p-4 sm:p-10">
    <MetalPlate class="flex w-full max-w-[31rem] flex-col gap-6 px-6 py-8 sm:gap-8 sm:px-11 sm:py-10">
      <div class="panel-bezel">
        <div
          class="panel-glass panel-glass-green flex justify-between gap-2 px-3 py-3 sm:px-4 sm:py-4"
          :class="{ shake: shaking }"
          role="group"
          aria-label="Code van 4 cijfers"
          data-testid="code-boxes"
          :data-shaking="shaking"
        >
          <div
            v-for="i in CODE_LENGTH"
            :key="i"
            class="panel-screen-green digit flex aspect-[3/4] w-[22%] items-center justify-center rounded-md text-6xl sm:text-7xl"
            :class="{ empty: digits[i - 1] === undefined && i - 1 !== digits.length }"
            data-testid="code-box"
          >
            <template v-if="digits[i - 1] !== undefined">{{ digits[i - 1] }}</template>
            <span v-else class="underscore" :class="{ 'panel-cursor': i - 1 === digits.length }" aria-hidden="true" />
          </div>
        </div>
      </div>
      <span class="sr-only" aria-live="polite">{{ digits.length }} van de 4 cijfers ingevuld</span>
      <div v-if="error" class="panel-bezel" role="alert">
        <div class="panel-glass panel-screen-amber prompt px-4 py-3 text-xl leading-snug" data-testid="connect-error">
          {{ error }}
        </div>
      </div>

      <div class="grid grid-cols-3 gap-5 sm:gap-6" data-testid="keypad">
        <button
          v-for="key in KEYS"
          :key="key"
          type="button"
          class="panel-key h-18 text-5xl sm:h-23"
          :disabled="busy || complete"
          :data-testid="`key-${key}`"
          @click="press(key)"
        >
          {{ key }}
        </button>
        <button
          type="button"
          class="panel-key panel-key-red h-18 sm:h-23"
          aria-label="Wissen"
          :disabled="busy || digits.length === 0"
          data-testid="key-erase"
          @click="erase"
        >
          <Delete class="size-10" :stroke-width="2.4" aria-hidden="true" />
        </button>
        <button
          type="button"
          class="panel-key h-18 text-5xl sm:h-23"
          :disabled="busy || complete"
          data-testid="key-0"
          @click="press('0')"
        >
          0
        </button>
        <button
          type="button"
          class="panel-key panel-key-green h-18 sm:h-23"
          :aria-label="busy ? 'Verbinden…' : 'Verbinden'"
          :disabled="!complete || busy"
          data-testid="connect-submit"
          @click="connect"
        >
          <Check class="size-11" :stroke-width="3" aria-hidden="true" />
        </button>
      </div>
    </MetalPlate>
  </section>
</template>

<style scoped>
.digit {
  background: rgb(124 255 154 / 0.06);
  box-shadow: inset 0 0 0 2px rgb(124 255 154 / 0.18);
}
.prompt::before {
  content: '> ';
}
.underscore::before {
  content: '_';
}
.digit.empty {
  opacity: 0.15;
  text-shadow: none;
}
@keyframes shake {
  0%,
  100% {
    transform: translateX(0);
  }
  20%,
  60% {
    transform: translateX(-12px);
  }
  40%,
  80% {
    transform: translateX(12px);
  }
}
.shake {
  animation: shake 0.45s ease-in-out;
}
@media (prefers-reduced-motion: reduce) {
  .shake {
    animation: none;
  }
}
</style>
