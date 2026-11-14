/**
 * #12 Metingen: the ECharts option of the timeline (sprint 6b, track D). One grid per open lane, under each other,
 * all with the same time axis; `axisPointer.link` draws one crosshair through all of them. Outings are a hatched
 * area over the whole height, with vertical lines at "log binnen" and "beoordeeld" and a red line at "nu".
 */
import type { EChartsOption, MarkAreaComponentOption, MarkLineComponentOption, SeriesOption } from 'echarts'

import {
  type Lane,
  LAYER_LABELS,
  MODE_LABELS,
  QUEST_OUTCOME_LABELS,
  REFERENCE,
  SENSOR_LANES,
  describeMoment,
  energySteps,
  formatMoment,
  modeSegments,
  ms,
  periodEnd,
  previewMarks,
  questBars,
  storyPoints,
  type QuestOutcome,
} from './timelineModel'
import type { GameSettingsPreview, Timeline } from '@/types'

/** Colours resolved from the design tokens (`readTimelineColors`); ECharts draws SVG and needs real values. */
export interface TimelineColors {
  ink: string
  muted: string
  hairline: string
  line: string
  reference: string
  success: string
  warning: string
  open: string
  outing: string
  story: string
  now: string
  still: string
  walk: string
  run: string
}

const TOKENS: Readonly<Record<keyof TimelineColors, string>> = {
  ink: '--brand-ink',
  muted: '--brand-ink-muted',
  hairline: '--brand-hairline',
  line: '--brand-element-water',
  reference: '--brand-warning',
  success: '--brand-success',
  warning: '--brand-warning',
  open: '--brand-element-ice',
  outing: '--brand-element-nature',
  story: '--brand-element-wind',
  now: '--brand-primary-ink',
  still: '--brand-hairline',
  walk: '--brand-element-ice',
  run: '--brand-element-water',
}

/** The token values of the current theme; `currentColor` where the browser gives none (tests). */
export function readTimelineColors(element: Element = document.documentElement): TimelineColors {
  const style = getComputedStyle(element)
  const entries = Object.entries(TOKENS).map(([name, token]) => [
    name,
    style.getPropertyValue(token).trim() || 'currentColor',
  ])
  return Object.fromEntries(entries) as unknown as TimelineColors
}

export interface TimelineOptionInput {
  timeline: Timeline
  lanes: Lane[]
  now: number
  colors: TimelineColors
  preview?: GameSettingsPreview | null
}

const LEFT = 150
const TOP = 8
const GAP = 10
const AXIS_HEIGHT = 28
const LAYER_GAP = 22

/** Pixel height of the chart for these open lanes. */
export function timelineHeight(lanes: Lane[]): number {
  let height = TOP + AXIS_HEIGHT
  let layer: string | null = null
  for (const lane of lanes) {
    if (lane.layer !== layer) height += LAYER_GAP
    layer = lane.layer
    height += lane.height + GAP
  }
  return height
}

function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`)
}

type Point = [number, number | null]

/** Name of a markArea item of an outing; the chart reads the id back on a click. */
export function outingAreaName(id: number): string {
  return `outing-${id}`
}

export function outingIdFromName(name: unknown): number | null {
  const match = typeof name === 'string' ? /^outing-(\d+)$/.exec(name) : null
  return match ? Number(match[1]) : null
}

const OUTCOME_COLOR: Readonly<Record<QuestOutcome, keyof TimelineColors>> = {
  completed: 'success',
  partial: 'warning',
  cancelled: 'muted',
  open: 'open',
}

export function buildTimelineOption({
  timeline,
  lanes,
  now,
  colors,
  preview = null,
}: TimelineOptionInput): EChartsOption {
  const from = ms(timeline.from)
  const to = ms(timeline.to)
  const end = periodEnd(timeline, now)
  const slots = timeline.sensors
  const grids: NonNullable<EChartsOption['grid']> = []
  const xAxes: NonNullable<EChartsOption['xAxis']> = []
  const yAxes: NonNullable<EChartsOption['yAxis']> = []
  const series: SeriesOption[] = []
  const titles: NonNullable<EChartsOption['title']> = []

  const outings = timeline.derived.outings.map((o) => ({
    ...o,
    start: ms(o.started_at),
    end: o.ended_at ? ms(o.ended_at) : Math.max(ms(o.started_at), end),
  }))

  /** Hatched outings over the whole height, "beoordeeld" and "nu" as vertical lines; in every lane. */
  function backdrop(first: boolean): { markArea: MarkAreaComponentOption; markLine: MarkLineComponentOption } {
    const lines: NonNullable<MarkLineComponentOption['data']> = outings
      .filter((o) => o.log_received_at)
      .map((o) => ({
        xAxis: ms(o.log_received_at!),
        name: 'log binnen',
        lineStyle: { color: colors.outing, type: 'dotted' as const },
        label: { show: first, formatter: 'log binnen', color: colors.muted },
      }))
    lines.push(
      ...outings
        .filter((o) => o.evaluated_at)
        .map((o) => ({
          xAxis: ms(o.evaluated_at!),
          name: 'beoordeeld',
          lineStyle: { color: colors.muted, type: 'dashed' as const },
          label: { show: first, formatter: 'beoordeeld', color: colors.muted },
        })),
    )
    if (now >= from && now <= to)
      lines.push({
        xAxis: now,
        name: 'nu',
        lineStyle: { color: colors.now, type: 'solid' as const, width: 2 },
        label: { show: first, formatter: 'nu', color: colors.now },
      })
    return {
      markArea: {
        silent: true,
        itemStyle: { color: colors.outing, opacity: 0.08 },
        data: outings.map((o) => [{ xAxis: o.start }, { xAxis: o.end }]),
      },
      markLine: { silent: true, symbol: 'none', animation: false, data: lines },
    }
  }

  let top = TOP
  let layer: string | null = null
  lanes.forEach((lane, index) => {
    if (lane.layer !== layer) {
      top += LAYER_GAP
      titles.push({
        text: LAYER_LABELS[lane.layer],
        left: 4,
        top: top - LAYER_GAP + 2,
        textStyle: { fontSize: 13, fontWeight: 'bold', color: colors.ink },
      })
    }
    layer = lane.layer
    const last = index === lanes.length - 1
    grids.push({ left: LEFT, right: 16, top, height: lane.height })
    xAxes.push({
      type: 'time',
      gridIndex: index,
      min: from,
      max: to,
      axisLabel: { show: last, color: colors.muted, hideOverlap: true },
      axisTick: { show: last },
      axisLine: { lineStyle: { color: colors.hairline } },
      splitLine: { show: false },
    })
    const base = { xAxisIndex: index, yAxisIndex: index, animation: false } as const
    const axisName = {
      name: lane.label,
      nameLocation: 'middle' as const,
      nameRotate: 0,
      nameGap: LEFT - 12,
      nameTextStyle: { color: colors.ink, fontWeight: 'bold' as const, align: 'left' as const },
    }
    const valueAxis = (min: number, max?: number) => ({
      type: 'value' as const,
      gridIndex: index,
      min,
      max,
      splitNumber: 2,
      axisLabel: { color: colors.muted, fontSize: 10 },
      splitLine: { lineStyle: { color: colors.hairline, opacity: 0.5 } },
      ...axisName,
    })
    const hiddenAxis = {
      type: 'value' as const,
      gridIndex: index,
      min: 0,
      max: 1,
      show: true,
      axisLabel: { show: false },
      splitLine: { show: false },
      axisTick: { show: false },
      axisLine: { show: false },
      ...axisName,
    }
    top += lane.height + GAP

    const { markArea, markLine } = backdrop(index === 0)
    // The carrier draws the backdrop and keeps the grid alive when the lane has no data.
    const carrier: SeriesOption = {
      ...base,
      type: 'line',
      id: `${lane.key}:backdrop`,
      data: [],
      markArea,
      markLine,
      silent: true,
    }

    const lineSeries = (
      id: string,
      data: Point[],
      color: string,
      extra: Record<string, unknown> = {},
    ): SeriesOption => ({
      ...base,
      type: 'line',
      id,
      data,
      showSymbol: false,
      connectNulls: false,
      lineStyle: { color, width: 1.5 },
      itemStyle: { color },
      ...extra,
    })
    const thresholdLine = (value: number): MarkLineComponentOption => ({
      silent: true,
      symbol: 'none',
      lineStyle: { color: colors.reference, type: 'dashed' },
      label: { show: false },
      data: [{ yAxis: value }],
    })

    const sensor = SENSOR_LANES.find((s) => s.key === lane.key)
    if (lane.key === 'activity') {
      yAxes.push(hiddenAxis)
      const share = (key: 's' | 'w' | 'r'): Point[] =>
        slots.map((s) => {
          const total = s.activity.s + s.activity.w + s.activity.r
          return [ms(s.start), total > 0 ? s.activity[key] / total : null]
        })
      const area = (id: string, key: 's' | 'w' | 'r', color: string) =>
        lineSeries(id, share(key), color, {
          stack: 'activity',
          step: 'start',
          areaStyle: { color, opacity: 0.9 },
          lineStyle: { width: 0 },
        })
      series.push(
        area('activity:still', 's', colors.still),
        area('activity:walk', 'w', colors.walk),
        area('activity:run', 'r', colors.run),
      )
    } else if (lane.key === 'steps') {
      yAxes.push(valueAxis(0))
      series.push(
        lineSeries(
          'steps',
          slots.map((s) => [ms(s.start), s.steps]),
          colors.line,
        ),
      )
    } else if (sensor || lane.key.startsWith('telemetry:')) {
      const key = sensor?.key ?? lane.key.slice('telemetry:'.length)
      const isWifi = key === 'wifi_rssi'
      yAxes.push(
        key === 'gps_sats'
          ? valueAxis(0)
          : isWifi
            ? valueAxis(-100, -40)
            : key === 'battery_pct' || key === 'humidity'
              ? valueAxis(0, 100)
              : { ...valueAxis(0), scale: true, min: undefined },
      )
      const values = slots.map((s): Point => [ms(s.start), s.values[key]?.avg ?? null])
      const extra: Record<string, unknown> = {}
      if (key === 'gps_sats') extra.markLine = thresholdLine(REFERENCE.gpsSats)
      if (isWifi) extra.markLine = thresholdLine(REFERENCE.wifiDbm)
      series.push(lineSeries(key, values, colors.line, extra))
      // Min/max as a band when a slot covers more than one minute.
      if (timeline.resolution !== 'minute') {
        series.push(
          lineSeries(
            `${key}:min`,
            slots.map((s) => [ms(s.start), s.values[key]?.min ?? null]),
            colors.line,
            { lineStyle: { width: 0 }, stack: `${key}:band`, silent: true },
          ),
          lineSeries(
            `${key}:band`,
            slots.map((s) => {
              const stats = s.values[key]
              return [ms(s.start), stats ? stats.max - stats.min : null]
            }),
            colors.line,
            {
              lineStyle: { width: 0 },
              stack: `${key}:band`,
              areaStyle: { color: colors.line, opacity: 0.15 },
              silent: true,
            },
          ),
        )
      }
      const weatherKey = key === 'temp_c' ? 'temp_c' : key === 'humidity' ? 'humidity' : null
      if (weatherKey)
        series.push(
          lineSeries(
            `${key}:weather`,
            slots.map((s) => [ms(s.start), s.weather?.[weatherKey] ?? null]),
            colors.reference,
            {
              lineStyle: { color: colors.reference, type: 'dashed', width: 1.5 },
            },
          ),
        )
    } else if (lane.key === 'outdoor_score') {
      yAxes.push(valueAxis(0, 1))
      series.push(
        lineSeries(
          'outdoor_score',
          timeline.derived.outdoor_score.map((s) => [ms(s.start), s.outdoor_score]),
          colors.outing,
          {
            markLine: thresholdLine(REFERENCE.outdoorScore),
          },
        ),
      )
      const marks = previewMarks(timeline, preview)
      if (marks.length > 0)
        series.push(
          lineSeries(
            'outdoor_score:preview',
            marks.flatMap((m): Point[] => [
              [m.start, m.outdoorShare],
              [m.end, m.outdoorShare],
              [m.end, null],
            ]),
            colors.warning,
            { lineStyle: { color: colors.warning, type: 'dashed', width: 2 } },
          ),
        )
    } else if (lane.key === 'inout') {
      yAxes.push(hiddenAxis)
      const outside = (want: boolean): Point[] =>
        timeline.derived.outdoor_score.map((s) => [
          ms(s.start),
          s.outdoor_score === null ? null : s.outdoor_score >= REFERENCE.outdoorScore === want ? 1 : 0,
        ])
      series.push(
        lineSeries('inout:outside', outside(true), colors.outing, {
          step: 'start',
          areaStyle: { color: colors.outing, opacity: 0.7 },
          lineStyle: { width: 0 },
        }),
        lineSeries('inout:inside', outside(false), colors.still, {
          step: 'start',
          areaStyle: { color: colors.still, opacity: 0.7 },
          lineStyle: { width: 0 },
        }),
      )
    } else if (lane.key === 'runs') {
      yAxes.push(hiddenAxis)
      series.push({
        ...base,
        type: 'line',
        id: 'runs',
        data: [],
        markArea: {
          silent: true,
          data: timeline.derived.runs.map((r) => [
            {
              xAxis: ms(r.start),
              name: r.counts ? 'telt mee' : 'te kort',
              itemStyle: { color: r.counts ? colors.run : colors.muted, opacity: r.counts ? 0.9 : 0.4 },
            },
            { xAxis: ms(r.end) },
          ]),
        },
      })
      const marks = previewMarks(timeline, preview)
      if (marks.length > 0)
        series.push(
          lineSeries(
            'runs:preview',
            marks.flatMap((m): Point[] => [
              [m.start, 0.5],
              [m.end, 0.5],
              [m.end, null],
            ]),
            colors.warning,
            {
              lineStyle: { color: colors.warning, type: 'dashed', width: 2 },
              endLabel: { show: true, formatter: () => 'proef', color: colors.warning },
              markPoint: {
                symbol: 'roundRect',
                symbolSize: 1,
                label: { show: true, color: colors.warning, fontSize: 11 },
                data: marks.map((m) => ({ coord: [(m.start + m.end) / 2, 0.85], value: `proef: ${m.runs}` })),
              },
            },
          ),
        )
    } else if (lane.key === 'outing') {
      yAxes.push(hiddenAxis)
      series.push({
        ...base,
        type: 'line',
        id: 'outing',
        data: [],
        markArea: {
          silent: false,
          data: outings.map((o) => [
            {
              xAxis: o.start,
              name: outingAreaName(o.id),
              label: { show: false },
              itemStyle: {
                color: colors.outing,
                opacity: o.status === 'evaluated' ? 0.6 : 0.2,
                borderColor: colors.outing,
                borderWidth: 1.5,
                borderType: o.status === 'evaluated' ? 'solid' : 'dashed',
              },
            },
            { xAxis: o.end },
          ]),
        },
      })
    } else if (lane.key === 'energy') {
      yAxes.push(valueAxis(0, 100))
      const steps = energySteps(timeline)
      const data = steps.map((s) => ({
        value: [s.at, s.value],
        label: { show: s.change !== null, formatter: s.change ?? '', color: colors.ink, fontWeight: 'bold' as const },
      }))
      const lastStep = steps[steps.length - 1]
      if (lastStep && end > lastStep.at)
        data.push({
          value: [end, lastStep.value],
          label: { show: false, formatter: '', color: colors.ink, fontWeight: 'bold' },
        })
      series.push({
        ...base,
        type: 'line',
        id: 'energy',
        step: 'end',
        data,
        showSymbol: false,
        label: { show: true, position: 'top' },
        lineStyle: { color: colors.success, width: 2 },
        areaStyle: { color: colors.success, opacity: 0.12 },
        itemStyle: { color: colors.success },
      })
    } else if (lane.key === 'quest') {
      yAxes.push(hiddenAxis)
      series.push({
        ...base,
        type: 'line',
        id: 'quest',
        data: [],
        markArea: {
          silent: true,
          data: questBars(timeline, now).map((q) => [
            {
              xAxis: q.start,
              name: `#${q.questId} ${QUEST_OUTCOME_LABELS[q.outcome]}`,
              label: { show: true, position: 'inside', color: colors.ink, fontSize: 11 },
              itemStyle: { color: colors[OUTCOME_COLOR[q.outcome]], opacity: 0.45 },
            },
            { xAxis: q.end },
          ]),
        },
      })
    } else if (lane.key === 'story') {
      yAxes.push(hiddenAxis)
      series.push({
        ...base,
        type: 'scatter',
        id: 'story',
        symbolSize: 10,
        itemStyle: { color: colors.story },
        data: storyPoints(timeline).map((p) => ({ value: [p.at, 0.5], name: p.label })),
      })
    } else if (lane.key === 'mode') {
      yAxes.push(hiddenAxis)
      series.push({
        ...base,
        type: 'line',
        id: 'mode',
        data: [],
        markArea: {
          silent: true,
          data: modeSegments(timeline, now).map((m) => [
            {
              xAxis: m.start,
              name: MODE_LABELS[m.mode] ?? m.mode,
              label: { show: true, position: 'inside', color: colors.ink, fontSize: 11 },
              itemStyle: {
                color:
                  m.mode === 'connected' ? colors.success : m.mode === 'low_energy' ? colors.warning : colors.still,
                opacity: 0.35,
              },
            },
            { xAxis: m.end },
          ]),
        },
      })
    } else {
      yAxes.push(hiddenAxis)
    }
    series.push(carrier)
  })

  return {
    animation: false,
    textStyle: { fontFamily: 'inherit' },
    title: titles,
    grid: grids,
    xAxis: xAxes,
    yAxis: yAxes,
    series,
    axisPointer: {
      link: [{ xAxisIndex: 'all' }],
      lineStyle: { color: colors.ink, opacity: 0.6 },
      label: { show: false },
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'line' },
      confine: true,
      formatter: (params: unknown) => {
        const first = Array.isArray(params) ? params[0] : params
        const at = (first as { axisValue?: unknown } | undefined)?.axisValue
        if (typeof at !== 'number') return ''
        const rows = describeMoment(timeline, at, now)
          .map(
            ([label, value]) =>
              `<div style="display:flex;justify-content:space-between;gap:14px"><span>${escapeHtml(label)}</span><b>${escapeHtml(value)}</b></div>`,
          )
          .join('')
        return `<b>${escapeHtml(formatMoment(at))}</b>${rows}`
      },
    },
  }
}
