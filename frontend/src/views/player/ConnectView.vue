<script setup lang="ts">
/**
 * #10 Communicator verbinden (`/c/:deviceId`, the QR code on the communicator): the child taps the code of 4
 * digits under the screw cap on the own keypad (also with the keyboard) and connects. Error code table (sprint 5):
 * a wrong code (401) shakes the boxes and empties them, without text; 404 and 429 show the Dutch text of the
 * table (the screen passes it itself, Besluit "Foutteksten"); success → #2.
 */
import { Delete, Volume2, WifiOff } from '@lucide/vue'
import { useEventListener } from '@vueuse/core'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import CommunicatorFigure from '@/components/player/CommunicatorFigure.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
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
  <section
    data-testid="connect-view"
    class="bg-background text-foreground flex w-full flex-col gap-6 p-4 lg:gap-8 lg:p-10"
  >
    <header class="flex min-h-16 flex-wrap items-center justify-between gap-3">
      <div
        class="bg-card border-accent/60 flex items-center gap-3 rounded-full border-2 px-4 py-2 text-lg font-extrabold"
      >
        <span class="bg-primary blink size-4 rounded-full shadow-md" aria-hidden="true" />
        <WifiOff class="size-6" aria-hidden="true" />
        <span>Niet verbonden</span>
      </div>
      <div class="font-heading text-highlight text-2xl font-black tracking-wide">Communicator</div>
    </header>

    <div class="grid flex-1 items-center gap-8 lg:grid-cols-[17rem_minmax(0,24rem)_minmax(0,1fr)] lg:gap-12">
      <div class="hidden flex-col items-center gap-5 lg:flex">
        <CommunicatorFigure mode="unlinked" :size="150" />
        <div class="bg-card border-accent/60 rounded-2xl border-2 px-5 py-4 text-center">
          <div class="text-muted-foreground mb-1 flex items-center justify-center gap-2 text-base font-bold">
            <Volume2 class="size-5" aria-hidden="true" />
            <span>De communicator zegt:</span>
          </div>
          <span class="text-xl font-extrabold">“Niet verbonden. Log in.”</span>
        </div>
      </div>

      <div class="flex flex-col gap-6">
        <h1 class="font-heading text-highlight text-4xl leading-tight font-black tracking-wide md:text-5xl">
          Communicator gevonden
        </h1>
        <p class="text-xl leading-relaxed md:text-2xl">
          Draai de schroefdop eraf. Tik de <strong>4 cijfers</strong> in die je daar ziet.
        </p>
        <div
          class="flex gap-3 md:gap-4"
          :class="{ shake: shaking }"
          role="group"
          aria-label="Code van 4 cijfers"
          data-testid="code-boxes"
          :data-shaking="shaking"
        >
          <div
            v-for="i in CODE_LENGTH"
            :key="i"
            class="font-heading flex h-24 w-18 items-end justify-center rounded-2xl border-2 pb-3 text-5xl font-black md:h-26 md:w-21"
            :class="
              digits[i - 1] !== undefined
                ? 'bg-accent text-accent-foreground border-accent items-center pb-0'
                : i - 1 === digits.length
                  ? 'bg-card border-accent ring-accent/30 ring-4'
                  : 'bg-card border-accent/40'
            "
            data-testid="code-box"
          >
            <template v-if="digits[i - 1] !== undefined">{{ digits[i - 1] }}</template>
            <span v-else-if="i - 1 === digits.length" class="bg-accent blink h-1.5 w-10 rounded" aria-hidden="true" />
          </div>
        </div>
        <span class="sr-only" aria-live="polite">{{ digits.length }} van de 4 cijfers ingevuld</span>
        <Alert v-if="error" variant="destructive" class="p-4" data-testid="connect-error">
          <AlertDescription class="text-lg font-bold">{{ error }}</AlertDescription>
        </Alert>
        <p class="text-muted-foreground text-lg">Geen code? Vraag het aan wie je communicator bewaart.</p>
      </div>

      <div class="flex flex-col justify-end gap-5">
        <div class="grid grid-cols-3 gap-3 md:gap-4" data-testid="keypad">
          <Button
            v-for="key in KEYS"
            :key="key"
            variant="outline"
            class="border-accent/60 dark:border-accent/60 h-18 rounded-xl border-2 text-3xl font-black shadow-md"
            :disabled="busy || complete"
            :data-testid="`key-${key}`"
            @click="press(key)"
          >
            {{ key }}
          </Button>
          <Button
            variant="outline"
            class="text-muted-foreground h-18 rounded-xl border-2 text-xl font-extrabold shadow-md [&_svg:not([class*=size-])]:size-6"
            aria-label="Wissen"
            :disabled="busy || digits.length === 0"
            data-testid="key-erase"
            @click="erase"
          >
            <Delete aria-hidden="true" /> Wis
          </Button>
          <Button
            variant="outline"
            class="border-accent/60 dark:border-accent/60 h-18 rounded-xl border-2 text-3xl font-black shadow-md"
            :disabled="busy || complete"
            data-testid="key-0"
            @click="press('0')"
          >
            0
          </Button>
        </div>
        <Button
          class="font-heading border-accent h-24 rounded-xl border-2 text-3xl font-black tracking-wide shadow-md"
          :disabled="!complete || busy"
          data-testid="connect-submit"
          @click="connect"
        >
          {{ busy ? 'Verbinden…' : 'Verbinden' }}
        </Button>
      </div>
    </div>
  </section>
</template>

<style scoped>
@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.25;
  }
}
.blink {
  animation: blink 1.1s ease-in-out infinite;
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
  .blink,
  .shake {
    animation: none;
  }
}
</style>
