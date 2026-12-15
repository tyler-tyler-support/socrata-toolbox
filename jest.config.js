module.exports = {
  preset: 'ts-jest',
  testEnvironment: 'jsdom',
  roots: ['<rootDir>/src'],
  testMatch: ['**/__tests__/**/*.ts?(x)', '**/?(*.)+(spec|test).ts?(x)'],
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@shared/(.*)$': '<rootDir>/src/shared/$1',
    '^@portal/(.*)$': '<rootDir>/src/portal/$1',
    '^@popup/(.*)$': '<rootDir>/src/popup/$1',
    '\\.css$': '<rootDir>/src/__mocks__/styleMock.js',
  },
  setupFilesAfterEnv: ['<rootDir>/src/setupTests.ts'],
  collectCoverageFrom: [
    'src/**/*.{ts,tsx}',
    '!src/**/*.d.ts',
    '!src/**/__tests__/**',
    '!src/setupTests.ts',
  ],
  // Floors only go up: raise them when coverage rises, never lower them. Enforced in CI by `npm run test:coverage`.
  coverageThreshold: {
    global: {
      statements: 80,
      branches: 60,
      functions: 75,
      lines: 79,
    },
  },
};
