import { defineConfig } from '@playwright/test'
import { randomBytes } from 'node:crypto'
process.env.NEXUS_TEST_TOKEN ??= randomBytes(32).toString('hex')
export default defineConfig({
  testDir: './tests',
  workers: 1,
  timeout: 45000,
  use: { baseURL: 'http://127.0.0.1:8000', viewport: { width: 1440, height: 1000 }, trace: 'off' },
  webServer: {
    command: '..\\.venv\\Scripts\\python.exe ..\\backend\\tests\\serve_e2e.py',
    url: 'http://127.0.0.1:8000',
    reuseExistingServer: false,
    timeout: 20000,
  },
})
