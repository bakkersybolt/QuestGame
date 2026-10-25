import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import GameMapPanel from '@/components/play-area/GameMapPanel.vue'
import { mapSvgSample, playAreaWithTargets } from '@/test/fixtures/playArea'

describe('GameMapPanel', () => {
  it('shows the SVG inline, the numbered targets and the legend', () => {
    const wrapper = mount(GameMapPanel, { props: { playArea: playAreaWithTargets, svg: mapSvgSample } })
    expect(wrapper.get('[data-testid=game-map-svg]').find('svg').exists()).toBe(true)
    const numbered = playAreaWithTargets.places.filter((p) => p.number !== null)
    const items = wrapper.findAll('[data-testid=game-map-targets] li')
    expect(items).toHaveLength(numbered.length)
    expect(items[0]!.text()).toContain('Tuinhuisje of terras')
    expect(items[0]!.text()).toContain('16 m ZO')
    expect(wrapper.text()).toContain('Straal 50 m · waarschuwing vanaf 40 m')
    expect(wrapper.find('[data-testid=map-legend]').text()).toContain('Grens: lampje rood')
  })

  it('emits download', async () => {
    const wrapper = mount(GameMapPanel, { props: { playArea: playAreaWithTargets, svg: mapSvgSample } })
    await wrapper.get('[data-testid=playfield-download]').trigger('click')
    expect(wrapper.emitted('download')).toHaveLength(1)
  })

  it('shows an error with retry', async () => {
    const wrapper = mount(GameMapPanel, {
      props: { playArea: playAreaWithTargets, svg: null, error: 'Teken eerst je speelveld' },
    })
    expect(wrapper.get('[data-testid=game-map-error]').text()).toContain('Teken eerst je speelveld')
    await wrapper.get('[data-testid=game-map-error] button').trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)
  })

  it('shows the empty target list', () => {
    const wrapper = mount(GameMapPanel, { props: { playArea: { ...playAreaWithTargets, places: [] }, svg: null } })
    expect(wrapper.get('[data-testid=game-map-no-targets]').text()).toContain('Geen doelen gevonden')
  })
})
