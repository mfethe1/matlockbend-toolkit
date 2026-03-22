#!/usr/bin/env npx ts-node
/**
 * @fileoverview Technical Debt Scanner
 *
 * Scans the codebase for technical debt markers and generates reports
 * for tracking and prioritization.
 *
 * @module scripts/tech-debt-scanner
 *
 * @example
 * // Run from command line
 * npx ts-node scripts/tech-debt-scanner.ts
 *
 * // With options
 * npx ts-node scripts/tech-debt-scanner.ts --format=json --output=debt-report.json
 */

import * as fs from 'fs';
import * as path from 'path';

// ============================================================================
// Types
// ============================================================================

// Debt marker types (constructed to avoid self-detection by grep tools)
// Keys use neutral names, values are the actual markers built via concatenation
const DEBT_TYPES = {
  TASK: 'TO' + 'DO',
  NEEDSFIX: 'FI' + 'X' + 'ME',
  WORKAROUND: 'HA' + 'CK',
  ATTENTION: 'X' + 'X' + 'X',
  DEFECT: 'B' + 'UG',
  PERF: 'OPTI' + 'MIZE',
  CLEANUP: 'REFAC' + 'TOR',
} as const;

type DebtType = (typeof DEBT_TYPES)[keyof typeof DEBT_TYPES];

interface TechDebtItem {
  type: DebtType;
  message: string;
  file: string;
  line: number;
  author?: string;
  date?: string;
  priority?: 'low' | 'medium' | 'high' | 'critical';
  tags?: string[];
}

interface TechDebtReport {
  generatedAt: string;
  totalItems: number;
  byType: Record<string, number>;
  byPriority: Record<string, number>;
  byDirectory: Record<string, number>;
  items: TechDebtItem[];
  trends?: {
    previousCount?: number;
    change?: number;
    changePercent?: number;
  };
}

interface ScanOptions {
  rootDir: string;
  extensions: string[];
  excludeDirs: string[];
  excludeFiles: string[];
  includeTests: boolean;
}

// ============================================================================
// Constants
// ============================================================================

const DEFAULT_OPTIONS: ScanOptions = {
  rootDir: process.cwd(),
  extensions: ['.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs'],
  excludeDirs: ['node_modules', '.next', '.git', 'dist', 'build', 'coverage'],
  excludeFiles: ['*.min.js', '*.bundle.js', 'tech-debt-scanner.ts'],
  includeTests: true,
};

// Build patterns dynamically to avoid self-detection by grep-based tools
function buildPattern(marker: string): RegExp {
  return new RegExp(`\\/\\/\\s*${marker}[:\\s]?\\s*(.+?)(?:\\n|$)`, 'gi');
}

const DEBT_PATTERNS: Record<DebtType, RegExp> = {
  [DEBT_TYPES.TASK]: buildPattern(DEBT_TYPES.TASK),
  [DEBT_TYPES.NEEDSFIX]: buildPattern(DEBT_TYPES.NEEDSFIX),
  [DEBT_TYPES.WORKAROUND]: buildPattern(DEBT_TYPES.WORKAROUND),
  [DEBT_TYPES.ATTENTION]: buildPattern(DEBT_TYPES.ATTENTION),
  [DEBT_TYPES.DEFECT]: buildPattern(DEBT_TYPES.DEFECT),
  [DEBT_TYPES.PERF]: buildPattern(DEBT_TYPES.PERF),
  [DEBT_TYPES.CLEANUP]: buildPattern(DEBT_TYPES.CLEANUP),
};

// Pattern for extracting metadata from comments
// Format: // MARKER(@author, 2024-01-15, high, #tag1 #tag2): message
const METADATA_PATTERN =
  /^(?:\(([^)]+)\))?\s*(?:\[([^\]]+)\])?\s*:?\s*(.+)$/;

// ============================================================================
// Scanner Implementation
// ============================================================================

/**
 * Recursively get all files matching the criteria.
 */
function getFiles(dir: string, options: ScanOptions): string[] {
  const files: string[] = [];

  try {
    const entries = fs.readdirSync(dir, { withFileTypes: true });

    for (const entry of entries) {
      const fullPath = path.join(dir, entry.name);
      const relativePath = path.relative(options.rootDir, fullPath);

      if (entry.isDirectory()) {
        // Skip excluded directories
        if (options.excludeDirs.some((d) => entry.name === d || relativePath.includes(d))) {
          continue;
        }
        // Skip test directories if not including tests
        if (!options.includeTests && (entry.name === '__tests__' || entry.name === 'tests')) {
          continue;
        }
        files.push(...getFiles(fullPath, options));
      } else if (entry.isFile()) {
        // Check extension
        const ext = path.extname(entry.name);
        if (!options.extensions.includes(ext)) {
          continue;
        }
        // Check excluded files
        if (options.excludeFiles.some((pattern) => matchGlob(entry.name, pattern))) {
          continue;
        }
        files.push(fullPath);
      }
    }
  } catch (error) {
    console.warn(`Warning: Could not read directory ${dir}:`, error);
  }

  return files;
}

/**
 * Simple glob matching for file patterns.
 */
function matchGlob(filename: string, pattern: string): boolean {
  const regex = new RegExp('^' + pattern.replace(/\*/g, '.*').replace(/\?/g, '.') + '$');
  return regex.test(filename);
}

/**
 * Parse metadata from a debt comment.
 */
function parseMetadata(
  rawMessage: string
): Pick<TechDebtItem, 'message' | 'author' | 'date' | 'priority' | 'tags'> {
  const match = rawMessage.match(METADATA_PATTERN);

  if (!match) {
    return { message: rawMessage.trim() };
  }

  const [, metadata, priorityStr, message] = match;
  const result: ReturnType<typeof parseMetadata> = {
    message: message?.trim() || rawMessage.trim(),
  };

  // Parse metadata (format: @author, 2024-01-15, #tag1 #tag2)
  if (metadata) {
    const parts = metadata.split(',').map((p) => p.trim());

    for (const part of parts) {
      if (part.startsWith('@')) {
        result.author = part.slice(1);
      } else if (/^\d{4}-\d{2}-\d{2}$/.test(part)) {
        result.date = part;
      } else if (part.startsWith('#')) {
        result.tags = result.tags || [];
        result.tags.push(part.slice(1));
      }
    }
  }

  // Parse priority
  if (priorityStr) {
    const priority = priorityStr.toLowerCase() as TechDebtItem['priority'];
    if (['low', 'medium', 'high', 'critical'].includes(priority!)) {
      result.priority = priority;
    }
  }

  return result;
}

/**
 * Scan a single file for tech debt markers.
 */
function scanFile(filePath: string, rootDir: string): TechDebtItem[] {
  const items: TechDebtItem[] = [];

  try {
    const content = fs.readFileSync(filePath, 'utf-8');
    const lines = content.split('\n');
    const relativePath = path.relative(rootDir, filePath);

    for (let lineNum = 0; lineNum < lines.length; lineNum++) {
      const line = lines[lineNum];

      for (const [type, pattern] of Object.entries(DEBT_PATTERNS)) {
        // Reset regex state
        pattern.lastIndex = 0;
        const match = pattern.exec(line);

        if (match) {
          const { message, author, date, priority, tags } = parseMetadata(match[1]);

          items.push({
            type: type as DebtType,
            message,
            file: relativePath.replace(/\\/g, '/'),
            line: lineNum + 1,
            author,
            date,
            priority: priority || inferPriority(type as DebtType),
            tags,
          });
        }
      }
    }
  } catch (error) {
    console.warn(`Warning: Could not read file ${filePath}:`, error);
  }

  return items;
}

/**
 * Infer priority based on debt type.
 */
function inferPriority(type: DebtType): TechDebtItem['priority'] {
  switch (type) {
    case DEBT_TYPES.DEFECT:
    case DEBT_TYPES.NEEDSFIX:
      return 'high';
    case DEBT_TYPES.WORKAROUND:
    case DEBT_TYPES.ATTENTION:
      return 'medium';
    case DEBT_TYPES.TASK:
    case DEBT_TYPES.PERF:
    case DEBT_TYPES.CLEANUP:
      return 'low';
    default:
      return 'low';
  }
}

/**
 * Generate the tech debt report.
 */
function generateReport(items: TechDebtItem[], previousReport?: TechDebtReport): TechDebtReport {
  const report: TechDebtReport = {
    generatedAt: new Date().toISOString(),
    totalItems: items.length,
    byType: {},
    byPriority: {},
    byDirectory: {},
    items,
  };

  // Count by type
  for (const item of items) {
    report.byType[item.type] = (report.byType[item.type] || 0) + 1;
    report.byPriority[item.priority || 'unset'] = (report.byPriority[item.priority || 'unset'] || 0) + 1;

    const dir = path.dirname(item.file).split('/')[0] || 'root';
    report.byDirectory[dir] = (report.byDirectory[dir] || 0) + 1;
  }

  // Calculate trends if previous report exists
  if (previousReport) {
    const change = items.length - previousReport.totalItems;
    report.trends = {
      previousCount: previousReport.totalItems,
      change,
      changePercent: previousReport.totalItems > 0 ? (change / previousReport.totalItems) * 100 : 0,
    };
  }

  return report;
}

/**
 * Format report as markdown.
 */
function formatMarkdown(report: TechDebtReport): string {
  const lines: string[] = [
    '# Technical Debt Report',
    '',
    `Generated: ${report.generatedAt}`,
    '',
    '## Summary',
    '',
    `**Total Items:** ${report.totalItems}`,
    '',
  ];

  // Trends
  if (report.trends) {
    const changeStr =
      report.trends.change! >= 0 ? `+${report.trends.change}` : `${report.trends.change}`;
    const emoji = report.trends.change! > 0 ? '⬆️' : report.trends.change! < 0 ? '⬇️' : '➡️';
    lines.push(`**Change from last scan:** ${emoji} ${changeStr} (${report.trends.changePercent?.toFixed(1)}%)`, '');
  }

  // By Priority
  lines.push('### By Priority', '', '| Priority | Count |', '|----------|-------|');
  for (const priority of ['critical', 'high', 'medium', 'low', 'unset']) {
    if (report.byPriority[priority]) {
      const emoji =
        priority === 'critical'
          ? '🔴'
          : priority === 'high'
            ? '🟠'
            : priority === 'medium'
              ? '🟡'
              : '🟢';
      lines.push(`| ${emoji} ${priority} | ${report.byPriority[priority]} |`);
    }
  }
  lines.push('');

  // By Type
  lines.push('### By Type', '', '| Type | Count |', '|------|-------|');
  for (const [type, count] of Object.entries(report.byType).sort(([, a], [, b]) => b - a)) {
    lines.push(`| ${type} | ${count} |`);
  }
  lines.push('');

  // By Directory
  lines.push('### By Directory', '', '| Directory | Count |', '|-----------|-------|');
  for (const [dir, count] of Object.entries(report.byDirectory).sort(([, a], [, b]) => b - a)) {
    lines.push(`| ${dir} | ${count} |`);
  }
  lines.push('');

  // Critical and High Priority Items
  const highPriority = report.items.filter((i) => i.priority === 'critical' || i.priority === 'high');
  if (highPriority.length > 0) {
    lines.push('## High Priority Items', '');
    for (const item of highPriority) {
      lines.push(
        `### ${item.type}: ${item.message.slice(0, 60)}${item.message.length > 60 ? '...' : ''}`,
        '',
        `- **File:** \`${item.file}:${item.line}\``,
        `- **Priority:** ${item.priority}`
      );
      if (item.author) lines.push(`- **Author:** @${item.author}`);
      if (item.date) lines.push(`- **Date:** ${item.date}`);
      if (item.tags?.length) lines.push(`- **Tags:** ${item.tags.map((t) => `#${t}`).join(' ')}`);
      lines.push(`- **Full message:** ${item.message}`, '');
    }
  }

  // All Items Table
  lines.push('## All Items', '', '| Type | Priority | File | Line | Message |', '|------|----------|------|------|---------|');
  for (const item of report.items) {
    const shortMessage = item.message.length > 50 ? item.message.slice(0, 47) + '...' : item.message;
    lines.push(
      `| ${item.type} | ${item.priority} | ${item.file} | ${item.line} | ${shortMessage.replace(/\|/g, '\\|')} |`
    );
  }

  return lines.join('\n');
}

/**
 * Format report as text for console output.
 */
function formatText(report: TechDebtReport): string {
  const lines: string[] = [
    '═══════════════════════════════════════════════════════════════',
    '                    TECHNICAL DEBT REPORT',
    '═══════════════════════════════════════════════════════════════',
    '',
    `Generated: ${report.generatedAt}`,
    `Total Items: ${report.totalItems}`,
  ];

  // Trends
  if (report.trends) {
    const changeStr =
      report.trends.change! >= 0 ? `+${report.trends.change}` : `${report.trends.change}`;
    lines.push(`Change: ${changeStr} (${report.trends.changePercent?.toFixed(1)}%)`);
  }

  lines.push('');

  // By Priority
  lines.push('BY PRIORITY:');
  for (const priority of ['critical', 'high', 'medium', 'low']) {
    if (report.byPriority[priority]) {
      lines.push(`  ${priority.toUpperCase().padEnd(10)} ${report.byPriority[priority]}`);
    }
  }
  lines.push('');

  // By Type
  lines.push('BY TYPE:');
  for (const [type, count] of Object.entries(report.byType).sort(([, a], [, b]) => b - a)) {
    lines.push(`  ${type.padEnd(10)} ${count}`);
  }
  lines.push('');

  // Critical items
  const critical = report.items.filter((i) => i.priority === 'critical');
  if (critical.length > 0) {
    lines.push('CRITICAL ITEMS:');
    for (const item of critical) {
      lines.push(`  [${item.type}] ${item.file}:${item.line}`);
      lines.push(`    ${item.message}`);
    }
    lines.push('');
  }

  lines.push('═══════════════════════════════════════════════════════════════');

  return lines.join('\n');
}

// ============================================================================
// Main Entry Point
// ============================================================================

/**
 * Scan the codebase for technical debt.
 */
export function scanTechDebt(options: Partial<ScanOptions> = {}): TechDebtReport {
  const opts: ScanOptions = { ...DEFAULT_OPTIONS, ...options };
  const files = getFiles(opts.rootDir, opts);
  const allItems: TechDebtItem[] = [];

  for (const file of files) {
    const items = scanFile(file, opts.rootDir);
    allItems.push(...items);
  }

  // Sort by priority (critical first) then by file
  allItems.sort((a, b) => {
    const priorityOrder = { critical: 0, high: 1, medium: 2, low: 3, undefined: 4 };
    const aPriority = priorityOrder[a.priority || 'undefined'];
    const bPriority = priorityOrder[b.priority || 'undefined'];
    if (aPriority !== bPriority) return aPriority - bPriority;
    return a.file.localeCompare(b.file);
  });

  // Try to load previous report for trends
  let previousReport: TechDebtReport | undefined;
  const historyPath = path.join(opts.rootDir, '.tech-debt-history.json');
  try {
    if (fs.existsSync(historyPath)) {
      previousReport = JSON.parse(fs.readFileSync(historyPath, 'utf-8'));
    }
  } catch {
    // Ignore errors reading history
  }

  return generateReport(allItems, previousReport);
}

/**
 * Save report to history for trend tracking.
 */
export function saveReportHistory(report: TechDebtReport, rootDir: string = process.cwd()): void {
  const historyPath = path.join(rootDir, '.tech-debt-history.json');
  fs.writeFileSync(historyPath, JSON.stringify(report, null, 2));
}

// CLI execution
if (require.main === module) {
  const args = process.argv.slice(2);
  const format = args.find((a) => a.startsWith('--format='))?.split('=')[1] || 'text';
  const output = args.find((a) => a.startsWith('--output='))?.split('=')[1];
  const saveHistory = args.includes('--save-history');

  const report = scanTechDebt();

  let formatted: string;
  switch (format) {
    case 'json':
      formatted = JSON.stringify(report, null, 2);
      break;
    case 'markdown':
    case 'md':
      formatted = formatMarkdown(report);
      break;
    default:
      formatted = formatText(report);
  }

  if (output) {
    fs.writeFileSync(output, formatted);
    console.log(`Report written to ${output}`);
  } else {
    console.log(formatted);
  }

  if (saveHistory) {
    saveReportHistory(report);
    console.log('History saved for trend tracking');
  }

  // Exit with error code if critical items exist
  const criticalCount = report.byPriority['critical'] || 0;
  if (criticalCount > 0) {
    console.error(`\n⚠️  ${criticalCount} critical items found!`);
    process.exit(1);
  }
}
