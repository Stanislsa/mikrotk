const browserGlobals = Object.fromEntries([
  'window', 'document', 'navigator', 'location', 'history', 'localStorage',
  'Element', 'Node', 'CustomEvent', 'AbortController', 'AbortSignal', 'URL', 'URLSearchParams', 'requestAnimationFrame',
  'cancelAnimationFrame', 'fetch', 'Response', 'HTMLElement', 'Blob', 'console',
  'setTimeout', 'clearTimeout', 'setInterval', 'clearInterval',
].map((name) => [name, 'readonly']));

export default [
  { ignores: ['dist/**', 'node_modules/**', 'playwright-report/**', 'test-results/**'] },
  {
    files: ['src/**/*.js', 'tests/**/*.js', 'vite.config.js', 'playwright.config.js'],
    languageOptions: {
      ecmaVersion: 'latest', sourceType: 'module',
      globals: { ...browserGlobals, process: 'readonly' },
    },
    rules: {
      'no-undef': 'error',
      'no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
    },
  },
];
