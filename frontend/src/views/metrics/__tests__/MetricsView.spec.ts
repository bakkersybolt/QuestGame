import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import GameSettingsPanel from '@/components/metrics/settings/GameSettingsPanel.vue'
import MetricsView from '@/views/metrics/MetricsView.vue'

describe('MetricsView (foundation stub)', () => {
  it('shows the title', () => {
    expect(mount(MetricsView).get('h1').text()).toBe('Metingen')
  })

  it('has an empty settings panel for track E', () => {
    expect(mount(GameSettingsPanel).find('[data-testid="game-settings-panel"]').exists()).toBe(true)
  })
})
