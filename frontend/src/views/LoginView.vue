<script setup lang="ts">
/** #1 Inloggen: the one app password. Afterwards back to the screen in `?redirect=`, or to #2 Controlescherm. */
import { toTypedSchema } from '@vee-validate/zod'
import { KeyRound } from '@lucide/vue'
import { useForm } from 'vee-validate'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { z } from 'zod'

import FormAlert from '@/components/common/FormAlert.vue'
import { Button } from '@/components/ui/button'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { useFormFeedback } from '@/composables/useFormFeedback'
import { APP_NAME } from '@/config'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const form = useForm({
  validationSchema: toTypedSchema(z.object({ password: z.string().min(1, 'Vul het wachtwoord in.') })),
  initialValues: { password: '' },
})
const { formError, submit } = useFormFeedback(form, {
  fallback: 'Inloggen is niet gelukt.',
  messages: { 401: 'Wachtwoord onjuist', 429: 'Te veel pogingen, wacht een minuut' },
})
const busy = ref(false)

/** Only a path inside the app (`/speelveld`), never another site (`//evil.example`, `https://…`). */
function redirectTarget(): string | null {
  const redirect = route.query.redirect
  if (typeof redirect !== 'string' || !redirect.startsWith('/') || redirect.startsWith('//')) return null
  return redirect
}

const onSubmit = submit(async (values) => {
  busy.value = true
  try {
    await auth.login(values.password)
    await router.replace(redirectTarget() ?? { name: 'console' })
  } finally {
    busy.value = false
  }
})
</script>

<template>
  <div class="flex flex-1 items-center justify-center px-4 py-10">
    <section
      class="bg-card border-border flex w-full max-w-sm flex-col gap-6 rounded-2xl border-2 p-6 shadow-lg sm:p-8"
      data-testid="login-card"
    >
      <header class="flex flex-col items-center gap-3 text-center">
        <span class="bg-accent text-accent-foreground flex size-14 items-center justify-center rounded-full shadow-md">
          <KeyRound class="size-7" aria-hidden="true" />
        </span>
        <h1 class="font-heading text-highlight text-3xl font-bold tracking-wide">{{ APP_NAME }}</h1>
        <p class="text-muted-foreground">Vul het wachtwoord in om verder te gaan.</p>
      </header>

      <form class="flex flex-col gap-4" novalidate @submit.prevent="onSubmit">
        <FormField v-slot="{ componentField }" name="password">
          <FormItem>
            <FormLabel>Wachtwoord</FormLabel>
            <FormControl>
              <Input
                v-bind="componentField"
                type="password"
                autocomplete="current-password"
                class="h-11 text-base"
                data-testid="login-password"
                :disabled="busy"
              />
            </FormControl>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormAlert v-if="formError" data-testid="login-error">{{ formError }}</FormAlert>
        <Button
          type="submit"
          size="lg"
          class="font-heading h-11 text-base font-bold tracking-wide"
          data-testid="login-submit"
          :disabled="busy"
        >
          {{ busy ? 'Inloggen…' : 'Inloggen' }}
        </Button>
      </form>
    </section>
  </div>
</template>
