<script setup lang="ts">
/**
 * Sandbox example screen: the current look built from the real components with fixed data (no API, no store).
 * The skill `design-system` adjusts this screen after every change of tokens or building blocks.
 */
import { CircleCheck, Flame, Info, Snowflake, TreePine, Trophy } from '@lucide/vue'

import FormAlert from '@/components/common/FormAlert.vue'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

/** Colour tokens as Tailwind classes; the values live in `src/assets/brand/tokens.css`. */
const SWATCHES = [
  { name: 'primary', class: 'bg-primary text-primary-foreground' },
  { name: 'primary-ink', class: 'bg-card text-primary-ink' },
  { name: 'secondary', class: 'bg-secondary text-secondary-foreground' },
  { name: 'accent', class: 'bg-accent text-accent-foreground' },
  { name: 'muted', class: 'bg-muted text-muted-foreground' },
  { name: 'success', class: 'bg-success text-success-foreground' },
  { name: 'warning', class: 'bg-warning text-warning-foreground' },
  { name: 'destructive', class: 'bg-destructive text-destructive-foreground' },
  { name: 'element-fire', class: 'bg-element-fire text-element-fire-foreground' },
  { name: 'element-ice', class: 'bg-element-ice text-element-ice-foreground' },
  { name: 'element-nature', class: 'bg-element-nature text-element-nature-foreground' },
  { name: 'element-water', class: 'bg-element-water text-element-water-foreground' },
  { name: 'element-wind', class: 'bg-element-wind text-element-wind-foreground' },
]

/** One card per quest type in its element color (fixed example data). */
const QUESTS = [
  {
    title: 'Vuurloop',
    text: 'Ren vijf keer zo snel als je kunt.',
    icon: Flame,
    class: 'bg-element-fire text-element-fire-foreground',
  },
  {
    title: 'IJsbeeld',
    text: 'Sta een minuut zo stil als ijs.',
    icon: Snowflake,
    class: 'bg-element-ice text-element-ice-foreground',
  },
  {
    title: 'Woudwacht',
    text: 'Blijf een kwartier buiten.',
    icon: TreePine,
    class: 'bg-element-nature text-element-nature-foreground',
  },
]

/** Fixed example data: only here in the sandbox, never in a real view. */
const ITEMS = [
  { id: 1, title: 'Eerste voorbeeld', meta: 'Gewijzigd op 12 maart', done: true },
  { id: 2, title: 'Tweede voorbeeld met een wat langere naam', meta: 'Gewijzigd op 3 april', done: false },
  { id: 3, title: 'Derde voorbeeld', meta: 'Nieuw', done: false },
]
</script>

<template>
  <div class="flex flex-col gap-8" data-testid="voorbeeld-scherm">
    <header class="flex flex-col gap-1">
      <p class="text-primary-ink text-xs font-semibold tracking-wide uppercase">Voorbeeld</p>
      <h1 class="font-heading text-highlight text-3xl font-bold tracking-wide md:text-4xl">Koptekst van een scherm</h1>
      <p class="text-muted-foreground max-w-prose">
        Een gewone alinea in de bodytekst. Zo ziet lopende tekst eruit, met voldoende regelafstand om prettig te lezen.
      </p>
    </header>

    <section class="flex flex-col gap-3">
      <h2 class="text-lg font-semibold">Quest-kaarten</h2>
      <ul class="grid gap-4 sm:grid-cols-3">
        <li
          v-for="quest in QUESTS"
          :key="quest.title"
          :class="[quest.class, 'flex flex-col gap-2 rounded-2xl p-5 shadow-md']"
        >
          <component :is="quest.icon" class="size-6" aria-hidden="true" />
          <p class="font-heading text-lg font-bold tracking-wide">{{ quest.title }}</p>
          <p class="text-sm">{{ quest.text }}</p>
        </li>
      </ul>
      <div class="bg-card flex items-center gap-3 rounded-2xl border p-4">
        <Trophy class="text-success size-6 shrink-0" aria-hidden="true" />
        <p><span class="text-success font-bold">Quest gehaald!</span> Goud is de kleur van gelukt.</p>
      </div>
    </section>

    <section class="flex flex-col gap-3">
      <h2 class="text-lg font-semibold">Kleuren</h2>
      <ul class="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <li v-for="swatch in SWATCHES" :key="swatch.name" :class="[swatch.class, 'rounded-lg border p-3 text-sm']">
          {{ swatch.name }}
        </li>
      </ul>
    </section>

    <section class="flex flex-col gap-3">
      <h2 class="text-lg font-semibold">Knoppen</h2>
      <div class="flex flex-wrap gap-2">
        <Button>Opslaan</Button>
        <Button variant="secondary">Secundair</Button>
        <Button variant="outline">Annuleren</Button>
        <Button variant="ghost">Ghost</Button>
        <Button variant="destructive">Verwijderen</Button>
        <Button variant="link">Link</Button>
        <Button disabled>Opslaan…</Button>
      </div>
    </section>

    <div class="grid gap-6 md:grid-cols-2">
      <section class="bg-card flex flex-col gap-4 rounded-xl border p-5">
        <h2 class="text-lg font-semibold">Formulier</h2>
        <div class="flex flex-col gap-2">
          <Label for="voorbeeld-naam">Naam</Label>
          <Input id="voorbeeld-naam" model-value="Een ingevulde waarde" />
        </div>
        <div class="flex flex-col gap-2">
          <Label for="voorbeeld-fout">Veld met een fout</Label>
          <Input id="voorbeeld-fout" aria-invalid="true" model-value="" />
          <p class="text-destructive text-sm">Vul dit veld in.</p>
        </div>
        <FormAlert>Je gegevens konden niet worden opgeslagen. Probeer het later opnieuw.</FormAlert>
        <Button class="self-start">Opslaan</Button>
      </section>

      <section class="bg-card flex flex-col gap-3 rounded-xl border p-5">
        <h2 class="text-lg font-semibold">Lijst</h2>
        <ul class="flex flex-col">
          <li v-for="item in ITEMS" :key="item.id" class="hover:bg-muted flex items-center gap-3 rounded-lg px-2 py-2">
            <CircleCheck
              :class="['size-5 shrink-0', item.done ? 'text-success' : 'text-muted-foreground']"
              aria-hidden="true"
            />
            <div class="min-w-0 flex-1">
              <p class="truncate font-medium">{{ item.title }}</p>
              <p class="text-muted-foreground text-sm">{{ item.meta }}</p>
            </div>
          </li>
        </ul>
        <Alert>
          <Info aria-hidden="true" />
          <AlertTitle>Goed om te weten</AlertTitle>
          <AlertDescription>Een melding binnen een kaart, voor informatie die niet dringend is.</AlertDescription>
        </Alert>
      </section>
    </div>
  </div>
</template>
