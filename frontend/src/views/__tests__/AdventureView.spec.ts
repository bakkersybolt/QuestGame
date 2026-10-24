import { describe, expect, it } from 'vitest'

import { mountView } from '@/test/helpers'
import AdventureView from '@/views/AdventureView.vue'

describe('AdventureView', () => {
  it('announces the adventure and links to the play area setup', async () => {
    const { wrapper } = await mountView(AdventureView, '/')
    expect(wrapper.get('h1').text()).toBe('Avontuur')
    expect(wrapper.text()).toContain('Je avontuur begint binnenkort')

    const link = wrapper.get('[data-testid=adventure-play-area-link]')
    expect(link.attributes('href')).toBe('/speelveld')
    expect(link.text()).toContain('Speelveld instellen')
    wrapper.unmount()
  })
})
