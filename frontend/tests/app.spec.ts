import { test, expect } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  await page.addInitScript(
    (token) => sessionStorage.setItem('nexus-session', token),
    process.env.NEXUS_TEST_TOKEN!,
  )
  await page.goto('/')
  await expect(page.getByText('Monitoramento ativo', { exact: true })).toBeVisible()
})

test('real metrics update, process filtering and responsive dashboard', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await expect(page.getByText('MEMÓRIA RAM', { exact: true })).toBeVisible()
  const timestamp = page.locator('.summary-row').filter({ hasText: 'Última amostra' }).locator('strong')
  const first = await timestamp.textContent()
  await expect(timestamp).not.toHaveText(first!)
  await page.screenshot({ path: '../docs/overview.png', fullPage: true })
  await page.getByRole('button', { name: 'Processos', exact: true }).click()
  await expect(page.locator('tbody tr').first()).toBeVisible()
  await page.getByLabel('Ordenar processos').selectOption('cpu')
  await page.getByLabel('Buscar processo').fill('no-such-process-nexus')
  await expect(page.getByText('Nenhum processo encontrado.')).toBeVisible()
  await page.getByRole('button', { name: 'Visão geral', exact: true }).click()
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('.metrics').locator('..')).toHaveCSS('opacity', '1')
  await expect(page.getByRole('heading', { name: 'Visão geral', exact: true })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await page.screenshot({ path: '../docs/mobile.png', fullPage: true })
  expect(errors).toEqual([])
})

test('diagnostic collects real samples and persists history', async ({ page }) => {
  await page.getByRole('button', { name: 'Diagnósticos', exact: true }).click()
  await page.getByLabel('Janela de análise').selectOption('6')
  await page.getByRole('button', { name: 'Analisar meu computador', exact: true }).click()
  await expect(page.getByText('Operação em andamento', { exact: true })).toBeVisible()
  await expect(page.getByText('RELATÓRIO CONCLUÍDO', { exact: true })).toBeVisible({ timeout: 15000 })
  await expect(page.getByRole('button', { name: /alertas/ }).first()).toBeVisible({ timeout: 10000 })
  await page.getByRole('button', { name: 'Analisar meu computador', exact: true }).click()
  await expect(page.getByText('Operação em andamento', { exact: true })).toBeVisible()
  await expect(page.getByText('RELATÓRIO CONCLUÍDO', { exact: true })).toHaveCount(0)
  await expect(page.getByText('RELATÓRIO CONCLUÍDO', { exact: true })).toBeVisible({ timeout: 15000 })
  await expect(page.getByRole('columnheader', { name: 'Diferença', exact: true })).toBeVisible({
    timeout: 10000,
  })
})

test('assistant, registered routine, safe file analysis and settings', async ({ page }) => {
  await page.getByRole('button', { name: 'Assistente', exact: true }).click()
  await page.getByRole('button', { name: 'Processos por memória', exact: true }).click()
  await expect(page.getByText('Processos com maior utilização nas medições disponíveis.')).toBeVisible()
  await page.getByLabel('Comando para NEXUS').fill('cmd.exe')
  await page.getByRole('button', { name: 'Enviar', exact: true }).click()
  await expect(page.getByText(/Não reconheci esse comando/)).toBeVisible()
  await page.getByRole('button', { name: 'Automation Center', exact: true }).click()
  await page
    .locator('section')
    .filter({ has: page.getByRole('heading', { name: 'Modo Produtividade', exact: true }) })
    .getByRole('button', { name: 'Executar rotina', exact: true })
    .click()
  await expect(page.getByRole('button', { name: 'Confirmar execução', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Confirmar execução', exact: true }).click()
  await expect(page.getByText('Rotina enviada ao Windows.', { exact: true })).toBeVisible()
  await expect(page.getByText(/Revisar diagnóstico local/)).toBeVisible()
  await page.getByRole('button', { name: 'Explorador de arquivos', exact: true }).click()
  await page.getByRole('button', { name: 'Analisar pasta', exact: true }).click()
  await expect(page.getByText('ANÁLISE CONCLUÍDA', { exact: true })).toBeVisible({ timeout: 15000 })
  await expect(page.getByText(/1 grupos com SHA-256 idêntico/)).toBeVisible()
  await page.getByRole('button', { name: 'Configurações', exact: true }).click()
  await page.getByLabel('CPU elevada (%)', { exact: true }).fill('88')
  await page.getByRole('button', { name: 'Salvar limites', exact: true }).click()
  await expect(page.getByText('Limites de diagnóstico salvos.')).toBeVisible()
})

test('disconnected backend shows truthful state', async ({ page }) => {
  await page.route('**/api/**', (route) => route.abort())
  await expect(page.getByText('Aguardando conexão', { exact: true })).toBeVisible({ timeout: 7000 })
  await expect(page.getByText('Não foi possível atualizar.', { exact: true })).toBeVisible()
})

test('custom routine stays in catalog and waits for explicit confirmation', async ({ page }) => {
  await page.getByRole('button', { name: 'Automation Center', exact: true }).click()
  await page.getByLabel('Identificador', { exact: true }).fill('demo-safe')
  await page.getByLabel('Nome', { exact: true }).fill('Minha demonstração')
  await page.getByLabel('Descrição', { exact: true }).fill('Somente lista local')
  await page.getByLabel('Ação autorizada', { exact: true }).selectOption('tasks:local')
  await page.getByRole('button', { name: 'Adicionar etapa', exact: true }).click()
  await page.getByRole('button', { name: 'Salvar rotina', exact: true }).click()
  await expect(
    page.getByText('Rotina salva. A execução continua exigindo confirmação.', { exact: true }),
  ).toBeVisible()
  const card = page
    .locator('section')
    .filter({ has: page.getByRole('heading', { name: 'Minha demonstração', exact: true }) })
  await expect(card).toBeVisible({ timeout: 10000 })
  await card.getByRole('button', { name: 'Executar rotina', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Confirmar execução', exact: true })).toBeVisible()
  await page.route(
    '**/api/actions/*/confirm',
    (route) =>
      route.fulfill({
        status: 429,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Aguarde e tente novamente.' }),
      }),
    { times: 1 },
  )
  await page.getByRole('button', { name: 'Confirmar execução', exact: true }).click()
  await expect(page.getByText('Aguarde e tente novamente.', { exact: false })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Confirmar execução', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Cancelar', exact: true }).click()
  await expect(page.getByText('Execução cancelada.', { exact: true })).toBeVisible()
})

test('session fragment is removed and conversation survives reload', async ({ page }) => {
  await page.goto('/#token=' + process.env.NEXUS_TEST_TOKEN)
  await expect.poll(() => page.evaluate(() => location.hash.length)).toBe(0)
  await page.getByRole('button', { name: 'Assistente', exact: true }).click()
  await page.getByLabel('Comando para NEXUS').fill('Como está meu computador?')
  await page.getByRole('button', { name: 'Enviar', exact: true }).click()
  await expect(page.getByText(/processos ativos. Amostra:/)).toBeVisible()
  await page.reload()
  await page.getByRole('button', { name: 'Assistente', exact: true }).click()
  await expect(page.getByText(/processos ativos. Amostra:/)).toBeVisible()
})

test('activity recording survives navigation and reload, exports and compares runs', async ({ page }) => {
  test.setTimeout(65000)
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.getByRole('button', { name: 'Sessões por atividade', exact: true }).click()
  await page.getByLabel('Nome da atividade').fill('Build de demonstração')
  for (let run = 0; run < 2; run++) {
    await page.getByLabel('Nome da atividade').fill('Build de demonstração')
    await page.getByLabel('Contexto desta execução').fill(`Tentativa ${run + 1}`)
    await page.getByRole('button', { name: 'Iniciar sessão', exact: true }).click()
    await expect(page.getByText('Gravando: Build de demonstração')).toBeVisible()
    await page.getByLabel('Marcador de evento').fill('Iniciei a tarefa')
    await page.getByRole('button', { name: 'Marcar evento', exact: true }).click()
    await expect(page.getByText('Marcador registrado.', { exact: true })).toBeVisible()
    if (run === 0) {
      await page.reload()
      await page.getByRole('button', { name: 'Sessões por atividade', exact: true }).click()
      await expect(page.getByText('Gravando: Build de demonstração')).toBeVisible()
    }
    await expect(page.getByText(/Gravando:.*[3-9] amostras/)).toBeVisible({ timeout: 15000 })
    await page.getByRole('button', { name: 'Encerrar sessão', exact: true }).click()
    await expect(page.getByText('Sessão encerrada e salva neste computador.', { exact: true })).toBeVisible()
    await expect(page.getByText('CPU média:', { exact: false }).first()).toBeVisible()
    await expect(page.getByRole('button', { name: 'Iniciar sessão', exact: true })).toBeEnabled()
  }
  const select = page.getByLabel('Comparar com outra execução desta atividade')
  await expect(select.locator('option')).toHaveCount(2)
  await select.selectOption({ index: 1 })
  await expect(page.getByRole('table', { name: 'Comparação de sessões' })).toBeVisible()
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Exportar sessão JSON' }).click()
  expect((await download).suggestedFilename()).toMatch(/^nexus-sessao-.*\.json$/)
  await page.screenshot({ path: '../docs/activities.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect
    .poll(() =>
      page.evaluate(() =>
        [...document.querySelectorAll('main *')]
          .filter((e) => e.getBoundingClientRect().right > innerWidth + 1)
          .map((e) => e.tagName + '.' + e.className)
          .slice(0, 12),
      ),
    )
    .toEqual([])
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await page.screenshot({ path: '../docs/activities-mobile.png', fullPage: true })
  expect(errors).toEqual([])
})
