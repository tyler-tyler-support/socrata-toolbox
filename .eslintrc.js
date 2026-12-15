// Correctness-focused lint config: ESLint + TypeScript + React + hooks recommended rules.
// Formatting/style rules (quotes, commas, import order) are deliberately not enforced.
module.exports = {
  root: true,
  parser: '@typescript-eslint/parser',
  parserOptions: { ecmaVersion: 2020, sourceType: 'module', ecmaFeatures: { jsx: true } },
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
    'plugin:react/recommended',
    'plugin:react/jsx-runtime',
    'plugin:react-hooks/recommended',
  ],
  plugins: ['@typescript-eslint', 'react', 'react-hooks'],
  env: { browser: true, es2020: true, jest: true, node: true },
  settings: { react: { version: 'detect' } },
  ignorePatterns: ['dist/', 'coverage/', 'node_modules/', '*.config.js'],
  rules: {
    'react/prop-types': 'off', // TypeScript types the props
    '@typescript-eslint/no-explicit-any': 'warn',
    '@typescript-eslint/no-unused-vars': ['warn', { argsIgnorePattern: '^_', varsIgnorePattern: '^_', caughtErrors: 'none' }],
  },
  overrides: [
    {
      // Enforce the shared UI library rules (see CLAUDE.md "UI Library") in portal views.
      files: ['src/portal/**/*.{ts,tsx}'],
      rules: {
        'no-restricted-syntax': [
          'error',
          {
            selector: "JSXOpeningElement[name.name=/^(button|input|select|textarea|table)$/]",
            message: 'Use the Forge wrappers in @popup/components/ui (Button, TextField, SelectField, Table) instead of raw form/table elements.',
          },
        ],
        'no-restricted-imports': [
          'error',
          {
            patterns: [
              { group: ['recharts', 'chart.js', 'd3', 'victory', '@tremor/*'], message: 'Charts: use shadcn ChartContainer from @popup/components/ui/chart.' },
              { group: ['@tylertech/forge-react'], message: 'forge-react is deliberately not used; wrap elements with React.createElement.' },
              { group: ['@mui/*', 'antd', '@chakra-ui/*', 'react-bootstrap'], message: 'Use Tyler Forge via the wrappers in @popup/components/ui.' },
            ],
          },
        ],
      },
    },
  ],
};
