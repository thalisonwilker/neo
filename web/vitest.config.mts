import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./vitest.setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'lcov'],
      include: [
        'src/features/projetos/**/*.{ts,tsx}',
        'src/features/espacos/**/*.{ts,tsx}',
        'src/lib/api/neo-client.ts'
      ],
      exclude: ['src/**/*.test.{ts,tsx}'],
      thresholds: {
        lines: 90
      }
    },
    // Zero chamadas externas reais nos testes (docs/engineering/TESTING.md).
    clearMocks: true
  }
});
