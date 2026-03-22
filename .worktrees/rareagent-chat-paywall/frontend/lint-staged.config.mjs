/**
 * lint-staged Configuration
 *
 * Runs linting and formatting on staged files before commit.
 * Ensures code quality without slowing down the entire codebase check.
 */

export default {
  // TypeScript and JavaScript files
  '*.{ts,tsx,js,jsx,mjs,cjs}': [
    'eslint --fix --max-warnings=0',
    'prettier --write',
  ],

  // TypeScript type checking (run once for all TS files)
  '*.{ts,tsx}': () => 'tsc --noEmit --skipLibCheck',

  // JSON files
  '*.json': ['prettier --write'],

  // CSS files
  '*.css': ['prettier --write'],

  // Markdown files
  '*.md': ['prettier --write'],

  // YAML files
  '*.{yml,yaml}': ['prettier --write'],
};
