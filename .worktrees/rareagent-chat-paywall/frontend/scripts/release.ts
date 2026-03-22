#!/usr/bin/env npx ts-node
/**
 * @fileoverview Release Automation Script
 *
 * Automates the release process including version bumping, changelog generation,
 * git tagging, and release preparation.
 *
 * @module scripts/release
 *
 * @example
 * // Bump patch version
 * npx ts-node scripts/release.ts patch
 *
 * // Bump minor version
 * npx ts-node scripts/release.ts minor
 *
 * // Bump major version
 * npx ts-node scripts/release.ts major
 *
 * // Preview changes without committing
 * npx ts-node scripts/release.ts minor --dry-run
 */

import * as fs from 'fs';
import * as path from 'path';
import { execSync } from 'child_process';

// ============================================================================
// Types
// ============================================================================

type VersionBump = 'major' | 'minor' | 'patch' | 'premajor' | 'preminor' | 'prepatch' | 'prerelease';

interface ReleaseOptions {
  type: VersionBump;
  dryRun: boolean;
  skipTests: boolean;
  skipBuild: boolean;
  skipChangelog: boolean;
  preid?: string;
}

interface ConventionalCommit {
  type: string;
  scope?: string;
  subject: string;
  body?: string;
  breaking: boolean;
  hash: string;
  date: string;
}

interface ChangelogSection {
  title: string;
  commits: ConventionalCommit[];
}

// ============================================================================
// Constants
// ============================================================================

const COMMIT_TYPES: Record<string, { title: string; bump: VersionBump | null }> = {
  feat: { title: '✨ Features', bump: 'minor' },
  fix: { title: '🐛 Bug Fixes', bump: 'patch' },
  perf: { title: '⚡ Performance', bump: 'patch' },
  refactor: { title: '♻️ Refactoring', bump: null },
  docs: { title: '📚 Documentation', bump: null },
  test: { title: '✅ Tests', bump: null },
  build: { title: '🔧 Build', bump: null },
  ci: { title: '🔄 CI/CD', bump: null },
  chore: { title: '🧹 Chores', bump: null },
  style: { title: '💄 Styling', bump: null },
  revert: { title: '⏪ Reverts', bump: 'patch' },
};

// ============================================================================
// Utilities
// ============================================================================

/**
 * Execute a command and return stdout.
 */
function exec(command: string, options: { silent?: boolean } = {}): string {
  try {
    return execSync(command, {
      encoding: 'utf-8',
      stdio: options.silent ? 'pipe' : 'inherit',
    }).trim();
  } catch (error) {
    if (options.silent) {
      return '';
    }
    throw error;
  }
}

/**
 * Log with color.
 */
function log(message: string, type: 'info' | 'success' | 'warning' | 'error' = 'info'): void {
  const colors = {
    info: '\x1b[36m',
    success: '\x1b[32m',
    warning: '\x1b[33m',
    error: '\x1b[31m',
  };
  const reset = '\x1b[0m';
  console.log(`${colors[type]}${message}${reset}`);
}

/**
 * Parse semantic version string.
 */
function parseVersion(version: string): { major: number; minor: number; patch: number; prerelease?: string } {
  const match = version.match(/^v?(\d+)\.(\d+)\.(\d+)(?:-(.+))?$/);
  if (!match) {
    throw new Error(`Invalid version: ${version}`);
  }
  return {
    major: parseInt(match[1], 10),
    minor: parseInt(match[2], 10),
    patch: parseInt(match[3], 10),
    prerelease: match[4],
  };
}

/**
 * Bump version according to type.
 */
function bumpVersion(current: string, type: VersionBump, preid: string = 'alpha'): string {
  const { major, minor, patch, prerelease } = parseVersion(current);

  switch (type) {
    case 'major':
      return `${major + 1}.0.0`;
    case 'minor':
      return `${major}.${minor + 1}.0`;
    case 'patch':
      return `${major}.${minor}.${patch + 1}`;
    case 'premajor':
      return `${major + 1}.0.0-${preid}.0`;
    case 'preminor':
      return `${major}.${minor + 1}.0-${preid}.0`;
    case 'prepatch':
      return `${major}.${minor}.${patch + 1}-${preid}.0`;
    case 'prerelease':
      if (prerelease) {
        const match = prerelease.match(/(.+)\.(\d+)$/);
        if (match) {
          return `${major}.${minor}.${patch}-${match[1]}.${parseInt(match[2], 10) + 1}`;
        }
      }
      return `${major}.${minor}.${patch}-${preid}.0`;
    default:
      throw new Error(`Unknown version type: ${type}`);
  }
}

// ============================================================================
// Git Operations
// ============================================================================

/**
 * Get commits since last tag.
 */
function getCommitsSinceTag(): ConventionalCommit[] {
  const lastTag = exec('git describe --tags --abbrev=0 2>/dev/null || echo ""', { silent: true });
  const range = lastTag ? `${lastTag}..HEAD` : 'HEAD';
  const format = '%H|%ad|%s|%b§§§';
  const rawLog = exec(`git log ${range} --format="${format}" --date=short`, { silent: true });

  if (!rawLog) return [];

  const commits: ConventionalCommit[] = [];
  const entries = rawLog.split('§§§').filter(Boolean);

  for (const entry of entries) {
    const [hash, date, subject, body] = entry.split('|');
    const match = subject.match(/^(\w+)(?:\(([^)]+)\))?(!)?:\s*(.+)$/);

    if (match) {
      commits.push({
        type: match[1],
        scope: match[2],
        breaking: !!match[3] || body?.includes('BREAKING CHANGE'),
        subject: match[4],
        body: body?.trim(),
        hash: hash.slice(0, 7),
        date,
      });
    }
  }

  return commits;
}

/**
 * Determine version bump from commits.
 */
function determineVersionBump(commits: ConventionalCommit[]): VersionBump {
  let bump: VersionBump = 'patch';

  for (const commit of commits) {
    if (commit.breaking) {
      return 'major';
    }
    const typeConfig = COMMIT_TYPES[commit.type];
    if (typeConfig?.bump === 'minor') {
      bump = 'minor';
    }
  }

  return bump;
}

/**
 * Check for uncommitted changes.
 */
function hasUncommittedChanges(): boolean {
  const status = exec('git status --porcelain', { silent: true });
  return status.length > 0;
}

/**
 * Get current branch.
 */
function getCurrentBranch(): string {
  return exec('git rev-parse --abbrev-ref HEAD', { silent: true });
}

// ============================================================================
// Changelog Generation
// ============================================================================

/**
 * Generate changelog content from commits.
 */
function generateChangelog(version: string, commits: ConventionalCommit[], date: string): string {
  const sections: ChangelogSection[] = [];

  // Group commits by type
  const byType: Record<string, ConventionalCommit[]> = {};
  for (const commit of commits) {
    if (!byType[commit.type]) {
      byType[commit.type] = [];
    }
    byType[commit.type].push(commit);
  }

  // Breaking changes first
  const breaking = commits.filter((c) => c.breaking);
  if (breaking.length > 0) {
    sections.push({ title: '🚨 BREAKING CHANGES', commits: breaking });
  }

  // Other sections
  for (const [type, config] of Object.entries(COMMIT_TYPES)) {
    const typeCommits = byType[type]?.filter((c) => !c.breaking);
    if (typeCommits?.length) {
      sections.push({ title: config.title, commits: typeCommits });
    }
  }

  // Format output
  const lines: string[] = [`## [${version}] - ${date}`, ''];

  for (const section of sections) {
    if (section.commits.length === 0) continue;

    lines.push(`### ${section.title}`, '');
    for (const commit of section.commits) {
      const scope = commit.scope ? `**${commit.scope}:** ` : '';
      lines.push(`- ${scope}${commit.subject} (${commit.hash})`);
    }
    lines.push('');
  }

  return lines.join('\n');
}

/**
 * Update CHANGELOG.md file.
 */
function updateChangelog(content: string, rootDir: string): void {
  const changelogPath = path.join(rootDir, 'CHANGELOG.md');
  let existing = '';

  if (fs.existsSync(changelogPath)) {
    existing = fs.readFileSync(changelogPath, 'utf-8');
  } else {
    existing = '# Changelog\n\nAll notable changes to this project will be documented in this file.\n\n';
  }

  // Insert new content after header
  const headerEnd = existing.indexOf('\n## ');
  if (headerEnd > 0) {
    const header = existing.slice(0, headerEnd + 1);
    const rest = existing.slice(headerEnd + 1);
    existing = header + content + rest;
  } else {
    existing += '\n' + content;
  }

  fs.writeFileSync(changelogPath, existing);
}

// ============================================================================
// Package.json Operations
// ============================================================================

/**
 * Read and parse package.json.
 */
function readPackageJson(rootDir: string): { version: string; name: string; [key: string]: unknown } {
  const packagePath = path.join(rootDir, 'package.json');
  return JSON.parse(fs.readFileSync(packagePath, 'utf-8'));
}

/**
 * Update package.json version.
 */
function updatePackageJson(version: string, rootDir: string): void {
  const packagePath = path.join(rootDir, 'package.json');
  const pkg = readPackageJson(rootDir);
  pkg.version = version;
  fs.writeFileSync(packagePath, JSON.stringify(pkg, null, 2) + '\n');
}

// ============================================================================
// Release Process
// ============================================================================

/**
 * Run the release process.
 */
async function release(options: ReleaseOptions): Promise<void> {
  const rootDir = process.cwd();

  log('🚀 Starting release process...', 'info');

  // Pre-flight checks
  log('\n📋 Running pre-flight checks...', 'info');

  // Check for uncommitted changes
  if (hasUncommittedChanges() && !options.dryRun) {
    log('❌ Working directory has uncommitted changes. Commit or stash them first.', 'error');
    process.exit(1);
  }

  // Check branch
  const branch = getCurrentBranch();
  if (branch !== 'main' && branch !== 'master' && !options.dryRun) {
    log(`⚠️  Not on main branch (current: ${branch}). Continue anyway? Proceeding...`, 'warning');
  }

  // Get current version
  const pkg = readPackageJson(rootDir);
  const currentVersion = pkg.version;
  log(`📦 Current version: ${currentVersion}`, 'info');

  // Get commits and determine bump
  const commits = getCommitsSinceTag();
  log(`📝 Found ${commits.length} commits since last release`, 'info');

  if (commits.length === 0 && !options.dryRun) {
    log('⚠️  No commits since last release. Nothing to release.', 'warning');
    return;
  }

  // Determine version bump
  let bumpType = options.type;
  if (bumpType === 'patch' && commits.length > 0) {
    const suggested = determineVersionBump(commits);
    if (suggested !== 'patch') {
      log(`💡 Commits suggest ${suggested} bump (you specified ${bumpType})`, 'info');
    }
  }

  const newVersion = bumpVersion(currentVersion, bumpType, options.preid);
  log(`📈 New version: ${newVersion}`, 'success');

  // Run tests
  if (!options.skipTests) {
    log('\n🧪 Running tests...', 'info');
    if (!options.dryRun) {
      try {
        exec('npm test');
        log('✅ Tests passed', 'success');
      } catch {
        log('❌ Tests failed. Aborting release.', 'error');
        process.exit(1);
      }
    } else {
      log('  [dry-run] Would run: npm test', 'info');
    }
  }

  // Build
  if (!options.skipBuild) {
    log('\n🔨 Building project...', 'info');
    if (!options.dryRun) {
      try {
        exec('npm run build');
        log('✅ Build successful', 'success');
      } catch {
        log('❌ Build failed. Aborting release.', 'error');
        process.exit(1);
      }
    } else {
      log('  [dry-run] Would run: npm run build', 'info');
    }
  }

  // Update package.json
  log('\n📝 Updating package.json...', 'info');
  if (!options.dryRun) {
    updatePackageJson(newVersion, rootDir);
    log(`✅ Updated package.json to ${newVersion}`, 'success');
  } else {
    log(`  [dry-run] Would update package.json to ${newVersion}`, 'info');
  }

  // Generate changelog
  if (!options.skipChangelog) {
    log('\n📜 Generating changelog...', 'info');
    const today = new Date().toISOString().split('T')[0];
    const changelog = generateChangelog(newVersion, commits, today);

    if (!options.dryRun) {
      updateChangelog(changelog, rootDir);
      log('✅ Updated CHANGELOG.md', 'success');
    } else {
      log('  [dry-run] Would add to CHANGELOG.md:', 'info');
      console.log(changelog);
    }
  }

  // Git operations
  log('\n🔖 Creating git commit and tag...', 'info');
  if (!options.dryRun) {
    exec('git add package.json CHANGELOG.md');
    exec(`git commit -m "chore(release): ${newVersion}"`);
    exec(`git tag -a v${newVersion} -m "Release ${newVersion}"`);
    log(`✅ Created commit and tag v${newVersion}`, 'success');
  } else {
    log(`  [dry-run] Would commit and create tag v${newVersion}`, 'info');
  }

  // Summary
  log('\n═══════════════════════════════════════════════════════════════', 'success');
  log(`🎉 Release ${newVersion} prepared successfully!`, 'success');
  log('═══════════════════════════════════════════════════════════════', 'success');

  if (!options.dryRun) {
    log('\n📋 Next steps:', 'info');
    log('  1. Review the changes', 'info');
    log('  2. Push to remote: git push && git push --tags', 'info');
    log('  3. Create GitHub release (optional)', 'info');
    log('  4. Deploy to production', 'info');
  }
}

// ============================================================================
// CLI
// ============================================================================

function printHelp(): void {
  console.log(`
Release Automation Script

Usage: npx ts-node scripts/release.ts [type] [options]

Version Types:
  major       Bump major version (1.0.0 -> 2.0.0)
  minor       Bump minor version (1.0.0 -> 1.1.0)
  patch       Bump patch version (1.0.0 -> 1.0.1)
  premajor    Bump premajor (1.0.0 -> 2.0.0-alpha.0)
  preminor    Bump preminor (1.0.0 -> 1.1.0-alpha.0)
  prepatch    Bump prepatch (1.0.0 -> 1.0.1-alpha.0)
  prerelease  Bump prerelease (1.0.0-alpha.0 -> 1.0.0-alpha.1)

Options:
  --dry-run         Preview changes without committing
  --skip-tests      Skip running tests
  --skip-build      Skip building the project
  --skip-changelog  Skip changelog generation
  --preid=<id>      Prerelease identifier (default: alpha)
  --help            Show this help message

Examples:
  npx ts-node scripts/release.ts patch
  npx ts-node scripts/release.ts minor --dry-run
  npx ts-node scripts/release.ts premajor --preid=beta
`);
}

// Parse CLI arguments and run
const args = process.argv.slice(2);

if (args.includes('--help') || args.length === 0) {
  printHelp();
  process.exit(0);
}

const versionType = args.find((a) => !a.startsWith('--')) as VersionBump | undefined;
if (!versionType || !['major', 'minor', 'patch', 'premajor', 'preminor', 'prepatch', 'prerelease'].includes(versionType)) {
  log('❌ Invalid or missing version type. Use --help for usage.', 'error');
  process.exit(1);
}

const options: ReleaseOptions = {
  type: versionType,
  dryRun: args.includes('--dry-run'),
  skipTests: args.includes('--skip-tests'),
  skipBuild: args.includes('--skip-build'),
  skipChangelog: args.includes('--skip-changelog'),
  preid: args.find((a) => a.startsWith('--preid='))?.split('=')[1],
};

release(options).catch((error) => {
  log(`❌ Release failed: ${error.message}`, 'error');
  process.exit(1);
});
