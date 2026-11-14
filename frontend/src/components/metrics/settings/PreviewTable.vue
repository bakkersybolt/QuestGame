<script setup lang="ts">
/** "Proberen": per outing old against new (outdoor time, runs, fraction, passed); changed outcomes first (backend order). */
import { formatDateTime, formatOutdoor, questTypeLabel } from '@/components/outings/outingDisplay'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { cn } from '@/lib/utils'
import type { GameSettingsPreview } from '@/types'

defineProps<{ preview: GameSettingsPreview }>()

function fractionText(f: number | null): string {
  return f === null ? '–' : f.toFixed(4)
}

function passedText(passed: boolean | null): string {
  if (passed === null) return '–'
  return passed ? 'Gehaald' : 'Niet gehaald'
}
</script>

<template>
  <div data-testid="preview-table" class="flex flex-col gap-2">
    <p v-if="preview.outings.length === 0" class="text-muted-foreground text-sm">
      Geen rondjes om opnieuw te berekenen.
    </p>
    <div v-else class="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Rondje</TableHead>
            <TableHead>Buitentijd</TableHead>
            <TableHead>Renstukken</TableHead>
            <TableHead>Fraction</TableHead>
            <TableHead>Uitkomst</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow
            v-for="row in preview.outings"
            :key="row.outing_id"
            data-testid="preview-row"
            :data-changed="row.passed_changed"
            :class="cn(row.passed_changed && 'bg-muted')"
          >
            <TableCell>
              <div>{{ formatDateTime(row.started_at) }}</div>
              <div class="text-muted-foreground text-xs">{{ questTypeLabel(row.quest_type) }}</div>
            </TableCell>
            <TableCell
              >{{ formatOutdoor(row.old.outdoor_seconds) }} → {{ formatOutdoor(row.new.outdoor_seconds) }}</TableCell
            >
            <TableCell>{{ row.old.runs }} → {{ row.new.runs }}</TableCell>
            <TableCell>{{ fractionText(row.old.fraction) }} → {{ fractionText(row.new.fraction) }}</TableCell>
            <TableCell :class="cn(row.passed_changed && 'text-warning font-semibold')">
              {{ passedText(row.old.passed) }} → {{ passedText(row.new.passed) }}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>
    <p v-if="preview.skipped_receiving > 0" class="text-muted-foreground text-sm" data-testid="preview-skipped">
      {{ preview.skipped_receiving }} rondje(s) overgeslagen: de stukken komen nog binnen.
    </p>
  </div>
</template>
