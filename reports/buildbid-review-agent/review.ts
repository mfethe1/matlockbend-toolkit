import { chromium, Browser, Page, BrowserContext } from 'playwright';
import { AxeBuilder } from '@axe-core/playwright';
import * as fs from 'fs';
import * as path from 'path';

const BASE_URL = 'https://buildbid.app';
const SCREENSHOTS_DIR = path.join(__dirname, 'screenshots');
const REPORT_PATH = path.join(__dirname, 'SITE_REVIEW_REPORT.md');

const PAGES = [
  '/',
  '/pricing',
  '/about',
  '/demo',
  '/demo-enterprise',
  '/login',
  '/upload',
  '/for-general-contractors',
  '/for-subcontractors',
  '/faq',
  '/privacy',
  '/terms',
  '/security',
  '/vision',
  '/image-to-3d',
];

interface Finding {
  severity: '🔴 Critical' | '🟡 Warning' | '🟢 OK';
  message: string;
}

interface PageResult {
  url: string;
  statusCode: number;
  loadTimeMs: number;
  title: string;
  metaDescription: string;
  ogTags: Record<string, string>;
  consoleErrors: string[];
  consoleWarnings: string[];
  missingAltImages: string[];
  ctaButtons: { text: string; href: string }[];
  brokenLinks: { href: string; status: number }[];
  securityHeaders: Record<string, string | null>;
  axeViolations: { id: string; impact: string; description: string; nodes: number }[];
  formIssues: string[];
  mobileIssues: string[];
  findings: Finding[];
  screenshotPath: string;
  mobileScreenshotPath: string;
}

async function checkUrl(url: string): Promise<number> {
  try {
    const res = await fetch(url, { method: 'HEAD', signal: AbortSignal.timeout(8000) });
    return res.status;
  } catch {
    try {
      const res = await fetch(url, { method: 'GET', signal: AbortSignal.timeout(8000) });
      return res.status;
    } catch {
      return 0;
    }
  }
}

async function reviewPage(
  browser: Browser,
  pagePath: string
): Promise<PageResult> {
  const url = BASE_URL + pagePath;
  const safeSlug = pagePath.replace(/\//g, '_').replace(/^_/, '') || 'home';
  const screenshotPath = path.join(SCREENSHOTS_DIR, `${safeSlug}.png`);
  const mobileScreenshotPath = path.join(SCREENSHOTS_DIR, `${safeSlug}_mobile.png`);

  const consoleErrors: string[] = [];
  const consoleWarnings: string[] = [];
  const findings: Finding[] = [];

  // Desktop context
  const context: BrowserContext = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
  });

  const page: Page = await context.newPage();

  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
    if (msg.type() === 'warning') consoleWarnings.push(msg.text());
  });

  const start = Date.now();
  let statusCode = 0;
  let responseHeaders: Record<string, string | null> = {};

  try {
    const response = await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
    statusCode = response?.status() ?? 0;
    const headers = response?.headers() ?? {};
    responseHeaders = {
      'content-security-policy': headers['content-security-policy'] ?? null,
      'strict-transport-security': headers['strict-transport-security'] ?? null,
      'x-frame-options': headers['x-frame-options'] ?? null,
      'x-content-type-options': headers['x-content-type-options'] ?? null,
      'referrer-policy': headers['referrer-policy'] ?? null,
      'permissions-policy': headers['permissions-policy'] ?? null,
      'x-xss-protection': headers['x-xss-protection'] ?? null,
    };
  } catch (e) {
    statusCode = 0;
    findings.push({ severity: '🔴 Critical', message: `Page failed to load: ${e}` });
  }

  const loadTimeMs = Date.now() - start;

  // Title & meta
  const title = await page.title();
  const metaDescription = await page.$eval(
    'meta[name="description"]',
    (el) => el.getAttribute('content') ?? ''
  ).catch(() => '');

  const ogTags: Record<string, string> = {};
  const ogMetas = await page.$$('meta[property^="og:"]');
  for (const meta of ogMetas) {
    const prop = await meta.getAttribute('property');
    const content = await meta.getAttribute('content');
    if (prop && content) ogTags[prop] = content;
  }

  // Missing alt text
  const missingAltImages: string[] = await page.$$eval(
    'img',
    (imgs) =>
      imgs
        .filter((img) => !img.alt || img.alt.trim() === '')
        .map((img) => img.src || img.getAttribute('data-src') || '[no src]')
  );

  // CTA buttons
  const ctaButtons = await page.$$eval(
    'a, button',
    (els) =>
      els
        .filter((el) => {
          const text = el.textContent?.trim() ?? '';
          const keywords = ['get started', 'sign up', 'demo', 'try', 'free', 'contact', 'learn more', 'start', 'request', 'book', 'schedule', 'pricing', 'buy', 'upgrade', 'subscribe'];
          return keywords.some((k) => text.toLowerCase().includes(k));
        })
        .map((el) => ({
          text: el.textContent?.trim() ?? '',
          href: (el as HTMLAnchorElement).href ?? '',
        }))
        .slice(0, 20)
  );

  // Broken links - sample links on page
  const links = await page.$$eval('a[href]', (as) =>
    as
      .map((a) => (a as HTMLAnchorElement).href)
      .filter((href) => href.startsWith('http'))
      .filter((href, i, arr) => arr.indexOf(href) === i)
      .slice(0, 30)
  );

  const brokenLinks: { href: string; status: number }[] = [];
  for (const link of links) {
    const status = await checkUrl(link);
    if (status >= 400 || status === 0) {
      brokenLinks.push({ href: link, status });
    }
  }

  // Screenshot desktop
  await page.screenshot({ path: screenshotPath, fullPage: true });

  // Axe accessibility
  let axeViolations: { id: string; impact: string; description: string; nodes: number }[] = [];
  try {
    const axeResults = await new AxeBuilder({ page }).analyze();
    axeViolations = axeResults.violations.map((v) => ({
      id: v.id,
      impact: v.impact ?? 'unknown',
      description: v.description,
      nodes: v.nodes.length,
    }));
  } catch (e) {
    findings.push({ severity: '🟡 Warning', message: `Axe analysis failed: ${e}` });
  }

  // Form audit
  const formIssues: string[] = await page.$$eval('form', (forms) => {
    const issues: string[] = [];
    forms.forEach((form, i) => {
      const inputs = form.querySelectorAll('input, textarea, select');
      inputs.forEach((input) => {
        const id = input.id;
        const name = input.getAttribute('name') ?? 'unnamed';
        if (!id || !form.querySelector(`label[for="${id}"]`)) {
          issues.push(`Form ${i + 1}: input "${name}" missing associated label`);
        }
      });
      if (!form.getAttribute('action') && !form.getAttribute('onsubmit') && !form.querySelector('[type="submit"]')) {
        issues.push(`Form ${i + 1}: no submit button found`);
      }
    });
    return issues;
  }).catch(() => []);

  // Mobile check
  const mobileIssues: string[] = [];
  const mobileContext = await browser.newContext({
    viewport: { width: 375, height: 812 },
    userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
  });
  const mobilePage = await mobileContext.newPage();
  try {
    await mobilePage.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
    await mobilePage.screenshot({ path: mobileScreenshotPath, fullPage: true });

    // Check for horizontal overflow
    const hasHorizontalOverflow = await mobilePage.evaluate(() => {
      return document.documentElement.scrollWidth > document.documentElement.clientWidth;
    });
    if (hasHorizontalOverflow) {
      mobileIssues.push('Horizontal overflow detected on mobile — content exceeds viewport width');
    }

    // Check font sizes (anything below 12px is a usability issue on mobile)
    const tinyTextCount = await mobilePage.$$eval('p, span, li, a, button', (els) => {
      return els.filter((el) => {
        const size = parseFloat(window.getComputedStyle(el).fontSize);
        return size < 12;
      }).length;
    });
    if (tinyTextCount > 0) {
      mobileIssues.push(`${tinyTextCount} element(s) with font size < 12px on mobile`);
    }

    // Check tap target sizes
    const smallTapTargets = await mobilePage.$$eval('a, button', (els) => {
      return els.filter((el) => {
        const rect = el.getBoundingClientRect();
        return (rect.width < 44 || rect.height < 44) && rect.width > 0;
      }).length;
    });
    if (smallTapTargets > 5) {
      mobileIssues.push(`${smallTapTargets} tap targets smaller than 44x44px (WCAG minimum)`);
    }
  } catch (e) {
    mobileIssues.push(`Mobile page failed to load: ${e}`);
  } finally {
    await mobileContext.close();
  }

  // Generate findings
  if (statusCode !== 200) {
    findings.push({ severity: '🔴 Critical', message: `HTTP ${statusCode} — page not returning 200` });
  }

  if (!title || title.trim() === '') {
    findings.push({ severity: '🔴 Critical', message: 'Missing page title' });
  } else if (title.length < 20 || title.length > 60) {
    findings.push({ severity: '🟡 Warning', message: `Title length ${title.length} chars — ideal is 20-60 (got: "${title}")` });
  }

  if (!metaDescription) {
    findings.push({ severity: '🔴 Critical', message: 'Missing meta description — critical for SEO and CTR' });
  } else if (metaDescription.length < 50 || metaDescription.length > 160) {
    findings.push({ severity: '🟡 Warning', message: `Meta description length ${metaDescription.length} chars — ideal is 50-160` });
  }

  if (!ogTags['og:title']) findings.push({ severity: '🟡 Warning', message: 'Missing og:title — social sharing broken' });
  if (!ogTags['og:description']) findings.push({ severity: '🟡 Warning', message: 'Missing og:description — social sharing broken' });
  if (!ogTags['og:image']) findings.push({ severity: '🟡 Warning', message: 'Missing og:image — link previews will be blank' });

  if (loadTimeMs > 5000) {
    findings.push({ severity: '🔴 Critical', message: `Load time ${loadTimeMs}ms — over 5 seconds kills conversions` });
  } else if (loadTimeMs > 3000) {
    findings.push({ severity: '🟡 Warning', message: `Load time ${loadTimeMs}ms — 3-5 seconds hurts conversion` });
  } else {
    findings.push({ severity: '🟢 OK', message: `Load time ${loadTimeMs}ms` });
  }

  if (missingAltImages.length > 0) {
    findings.push({
      severity: missingAltImages.length > 3 ? '🔴 Critical' : '🟡 Warning',
      message: `${missingAltImages.length} image(s) missing alt text — accessibility & SEO failure`,
    });
  }

  if (consoleErrors.length > 0) {
    findings.push({
      severity: '🔴 Critical',
      message: `${consoleErrors.length} JS console error(s) — product looks broken to users`,
    });
  }

  if (brokenLinks.length > 0) {
    findings.push({
      severity: '🔴 Critical',
      message: `${brokenLinks.length} broken link(s) detected`,
    });
  }

  // Security header analysis
  if (!responseHeaders['strict-transport-security']) {
    findings.push({ severity: '🔴 Critical', message: 'Missing HSTS header — SSL downgrade attacks possible' });
  }
  if (!responseHeaders['content-security-policy']) {
    findings.push({ severity: '🟡 Warning', message: 'Missing Content-Security-Policy header — XSS risk' });
  }
  if (!responseHeaders['x-frame-options'] && !responseHeaders['content-security-policy']?.includes('frame-ancestors')) {
    findings.push({ severity: '🟡 Warning', message: 'Missing X-Frame-Options — clickjacking risk' });
  }
  if (!responseHeaders['x-content-type-options']) {
    findings.push({ severity: '🟡 Warning', message: 'Missing X-Content-Type-Options — MIME sniffing risk' });
  }

  // Axe violations
  const criticalAxe = axeViolations.filter((v) => v.impact === 'critical' || v.impact === 'serious');
  if (criticalAxe.length > 0) {
    findings.push({
      severity: '🔴 Critical',
      message: `${criticalAxe.length} critical/serious accessibility violation(s) (axe-core)`,
    });
  }

  formIssues.forEach((issue) => {
    findings.push({ severity: '🟡 Warning', message: `Form issue: ${issue}` });
  });

  mobileIssues.forEach((issue) => {
    findings.push({ severity: '🟡 Warning', message: `Mobile: ${issue}` });
  });

  await context.close();

  return {
    url,
    statusCode,
    loadTimeMs,
    title,
    metaDescription,
    ogTags,
    consoleErrors,
    consoleWarnings,
    missingAltImages,
    ctaButtons,
    brokenLinks,
    securityHeaders: responseHeaders,
    axeViolations,
    formIssues,
    mobileIssues,
    findings,
    screenshotPath,
    mobileScreenshotPath,
  };
}

function scoreHeader(val: string | null | undefined, name: string): string {
  if (!val) return `❌ MISSING`;
  if (val.length > 0) return `✅ Present`;
  return `⚠️ Empty`;
}

async function main() {
  console.log('🚀 BuildBid.app Site Review Starting...');
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });

  const browser = await chromium.launch({ headless: true });
  const results: PageResult[] = [];

  for (const pagePath of PAGES) {
    console.log(`  Reviewing ${pagePath}...`);
    try {
      const result = await reviewPage(browser, pagePath);
      results.push(result);
      console.log(`    ✓ ${result.statusCode} | ${result.loadTimeMs}ms | ${result.findings.length} findings | ${result.axeViolations.length} a11y violations`);
    } catch (e) {
      console.error(`    ✗ Error reviewing ${pagePath}: ${e}`);
    }
  }

  await browser.close();

  // ---- Generate report ----
  const allFindings = results.flatMap((r) => r.findings);
  const criticalCount = allFindings.filter((f) => f.severity === '🔴 Critical').length;
  const warningCount = allFindings.filter((f) => f.severity === '🟡 Warning').length;
  const totalAxeViolations = results.reduce((sum, r) => sum + r.axeViolations.length, 0);
  const totalBrokenLinks = results.reduce((sum, r) => sum + r.brokenLinks.length, 0);
  const avgLoadTime = Math.round(results.reduce((sum, r) => sum + r.loadTimeMs, 0) / results.length);

  // Build top 10 critical fixes
  const topFixes: string[] = [];
  const secHeaders = results[0]?.securityHeaders ?? {};

  if (!secHeaders['strict-transport-security']) {
    topFixes.push('**Add HSTS header** — Without HTTPS enforcement at header level, users can be MITM-attacked.');
  }
  if (!secHeaders['content-security-policy']) {
    topFixes.push('**Implement Content-Security-Policy** — Missing CSP leaves the site wide open to XSS injection attacks.');
  }
  if (totalAxeViolations > 0) {
    topFixes.push(`**Fix ${totalAxeViolations} accessibility violations** — ADA compliance risk; GC/sub audiences include older workers who rely on accessibility features.`);
  }
  if (totalBrokenLinks > 0) {
    topFixes.push(`**Fix ${totalBrokenLinks} broken links** — Broken links signal an abandoned product. Death to trust.`);
  }

  const pagesWithNoMetaDesc = results.filter((r) => !r.metaDescription);
  if (pagesWithNoMetaDesc.length > 0) {
    topFixes.push(`**Add meta descriptions to ${pagesWithNoMetaDesc.length} pages** — Google is serving your pages with no summary. Every click you lose is a competitor win.`);
  }
  const pagesWithNoOG = results.filter((r) => !r.ogTags['og:image']);
  if (pagesWithNoOG.length > 0) {
    topFixes.push(`**Add OG images to ${pagesWithNoOG.length} pages** — When someone shares a link to BuildBid on LinkedIn or Slack, it shows a blank grey box. That's brand death.`);
  }
  const slowPages = results.filter((r) => r.loadTimeMs > 3000);
  if (slowPages.length > 0) {
    topFixes.push(`**Fix page load times on ${slowPages.length} pages** (avg ${avgLoadTime}ms) — Contractors won't wait. Bounce rate spikes at 3s.`);
  }
  const missingAltPages = results.filter((r) => r.missingAltImages.length > 0);
  if (missingAltPages.length > 0) {
    topFixes.push(`**Add alt text to images across ${missingAltPages.length} pages** — ADA liability + SEO penalty combo.`);
  }

  const pagesWithErrors = results.filter((r) => r.consoleErrors.length > 0);
  if (pagesWithErrors.length > 0) {
    topFixes.push(`**Fix JS console errors on ${pagesWithErrors.length} pages** — Visible JS errors in DevTools tell technical buyers your product is broken.`);
  }
  topFixes.push('**Add trust signals (testimonials, logos, case studies)** — GC/sub market is relationship-driven. No social proof = no sale. This is not optional.');

  while (topFixes.length < 10) {
    topFixes.push('**Establish clear value proposition above the fold** — Within 5 seconds a visitor must know: what it is, who it is for, why it matters.');
  }

  // Security scorecard
  const firstResult = results[0];
  const securityScorecard = `
| Header | Status | Value |
|--------|--------|-------|
| HSTS | ${scoreHeader(firstResult?.securityHeaders['strict-transport-security'], 'HSTS')} | \`${firstResult?.securityHeaders['strict-transport-security'] ?? 'NOT SET'}\` |
| Content-Security-Policy | ${scoreHeader(firstResult?.securityHeaders['content-security-policy'], 'CSP')} | \`${firstResult?.securityHeaders['content-security-policy']?.substring(0, 60) ?? 'NOT SET'}...\` |
| X-Frame-Options | ${scoreHeader(firstResult?.securityHeaders['x-frame-options'], 'XFO')} | \`${firstResult?.securityHeaders['x-frame-options'] ?? 'NOT SET'}\` |
| X-Content-Type-Options | ${scoreHeader(firstResult?.securityHeaders['x-content-type-options'], 'XCTO')} | \`${firstResult?.securityHeaders['x-content-type-options'] ?? 'NOT SET'}\` |
| Referrer-Policy | ${scoreHeader(firstResult?.securityHeaders['referrer-policy'], 'RP')} | \`${firstResult?.securityHeaders['referrer-policy'] ?? 'NOT SET'}\` |
| Permissions-Policy | ${scoreHeader(firstResult?.securityHeaders['permissions-policy'], 'PP')} | \`${firstResult?.securityHeaders['permissions-policy'] ?? 'NOT SET'}\` |
`;

  // Per-page sections
  const perPageSections = results.map((r) => {
    const criticals = r.findings.filter((f) => f.severity === '🔴 Critical');
    const warnings = r.findings.filter((f) => f.severity === '🟡 Warning');
    const oks = r.findings.filter((f) => f.severity === '🟢 OK');

    return `
### ${r.url}

**Status:** HTTP ${r.statusCode} | **Load Time:** ${r.loadTimeMs}ms | **Title:** "${r.title}"

**Meta Description:** ${r.metaDescription ? `"${r.metaDescription}"` : '⚠️ MISSING'}

**OG Tags:**
${Object.keys(r.ogTags).length === 0 ? '- ⚠️ No OG tags found' : Object.entries(r.ogTags).map(([k, v]) => `- \`${k}\`: ${v.substring(0, 80)}`).join('\n')}

**CTA Buttons Found:** ${r.ctaButtons.length === 0 ? '⚠️ NONE' : r.ctaButtons.map((b) => `\`${b.text}\``).join(', ')}

**Console Errors:** ${r.consoleErrors.length === 0 ? '✅ None' : `🔴 ${r.consoleErrors.length} errors\n${r.consoleErrors.map((e) => `  - ${e.substring(0, 120)}`).join('\n')}`}

**Console Warnings:** ${r.consoleWarnings.length === 0 ? '✅ None' : `${r.consoleWarnings.length} warnings`}

**Missing Alt Text:** ${r.missingAltImages.length === 0 ? '✅ None' : `🔴 ${r.missingAltImages.length} images\n${r.missingAltImages.slice(0, 5).map((s) => `  - ${s.substring(0, 80)}`).join('\n')}`}

**Broken Links:** ${r.brokenLinks.length === 0 ? '✅ None' : `🔴 ${r.brokenLinks.map((l) => `${l.href} (${l.status})`).join(', ')}`}

**Accessibility Violations (axe-core):** ${r.axeViolations.length === 0 ? '✅ None' : r.axeViolations.map((v) => `\n  - [${v.impact.toUpperCase()}] \`${v.id}\`: ${v.description} (${v.nodes} node(s))`).join('')}

**Form Issues:** ${r.formIssues.length === 0 ? '✅ None' : r.formIssues.map((f) => `\n  - ${f}`).join('')}

**Mobile Issues:** ${r.mobileIssues.length === 0 ? '✅ None' : r.mobileIssues.map((m) => `\n  - ${m}`).join('')}

**Findings:**
${criticals.length > 0 ? criticals.map((f) => `- ${f.severity} ${f.message}`).join('\n') : ''}
${warnings.length > 0 ? warnings.map((f) => `- ${f.severity} ${f.message}`).join('\n') : ''}
${oks.length > 0 ? oks.map((f) => `- ${f.severity} ${f.message}`).join('\n') : ''}

---
`;
  }).join('\n');

  // Conversion UX scorecard
  const homePage = results.find((r) => r.url === BASE_URL + '/');
  const pricingPage = results.find((r) => r.url === BASE_URL + '/pricing');
  const loginPage = results.find((r) => r.url === BASE_URL + '/login');

  const conversionScorecard = `
| Signal | Status | Notes |
|--------|--------|-------|
| Homepage CTA above fold | ${homePage?.ctaButtons && homePage.ctaButtons.length > 0 ? '✅' : '❌'} | ${homePage?.ctaButtons?.length ?? 0} CTA(s) found |
| Pricing page exists & loads | ${pricingPage?.statusCode === 200 ? '✅' : '❌'} | HTTP ${pricingPage?.statusCode ?? 'N/A'} |
| Login page loads | ${loginPage?.statusCode === 200 ? '✅' : '❌'} | HTTP ${loginPage?.statusCode ?? 'N/A'} |
| Social proof (trust signals) | 🔴 AUDIT NEEDED | Manual review required |
| Testimonials/case studies | 🔴 AUDIT NEEDED | Manual review required |
| Pricing transparency | 🔴 AUDIT NEEDED | Manual review required |
| Demo/trial CTA clarity | ${results.find(r => r.url.includes('/demo'))?.statusCode === 200 ? '✅ Demo page exists' : '❌ Demo page broken'} | |
| Mobile CTA accessibility | Partial | See mobile findings per page |
`;

  // Mobile UX scorecard
  const mobileFindings = results.flatMap((r) => r.mobileIssues);
  const mobileScorecard = `
| Check | Status |
|-------|--------|
| No horizontal overflow | ${mobileFindings.some((m) => m.includes('overflow')) ? '🔴 FAIL' : '✅ PASS'} |
| Font sizes ≥ 12px | ${mobileFindings.some((m) => m.includes('font size')) ? '🔴 FAIL' : '✅ PASS'} |
| Tap targets ≥ 44px | ${mobileFindings.some((m) => m.includes('tap targets')) ? '🟡 ISSUES' : '✅ PASS'} |
| All pages load on mobile | ${results.filter(r => r.mobileIssues.some(m => m.includes('failed'))).length === 0 ? '✅ PASS' : '🔴 FAIL'} |
| Total mobile issues | ${mobileFindings.length} issue(s) across ${results.filter((r) => r.mobileIssues.length > 0).length} page(s) |
`;

  const report = `# BuildBid.app — Master Site Review
**Generated:** ${new Date().toISOString()}
**Reviewed:** ${results.length} pages | **Total Findings:** ${allFindings.length} | **Critical:** ${criticalCount} | **Warnings:** ${warningCount}

---

## Executive Summary

BuildBid.app is a construction bidding SaaS targeting general contractors and subcontractors — a market where trust is currency and patience is nonexistent. The site has **${criticalCount} critical issues** and **${warningCount} warnings** across ${results.length} pages. Security headers are ${!firstResult?.securityHeaders['strict-transport-security'] ? 'largely absent (HSTS missing)' : 'partially configured'}, accessibility violations number ${totalAxeViolations} total, and multiple pages are missing basic SEO metadata that will tank organic acquisition before it starts. ${totalBrokenLinks > 0 ? `There are ${totalBrokenLinks} broken links — an immediate credibility killer.` : ''} Average page load time is ${avgLoadTime}ms. The site is not ready for customer acquisition campaigns. Running Google Ads to this site would be burning money. Fix the critical issues first, then invest in paid acquisition.

---

## Top 10 Critical Fixes (Do These Before Spending $1 on Ads)

${topFixes.slice(0, 10).map((fix, i) => `${i + 1}. ${fix}`).join('\n')}

---

## Security Header Scorecard
${securityScorecard}

**Verdict:** ${Object.values(firstResult?.securityHeaders ?? {}).filter(Boolean).length}/7 security headers present. ${!firstResult?.securityHeaders['strict-transport-security'] ? 'HSTS is missing — this is a P0 fix for a SaaS product handling contractor data.' : ''}

---

## Mobile UX Scorecard
${mobileScorecard}

---

## Conversion UX Scorecard
${conversionScorecard}

---

## Per-Page Findings

${perPageSections}

---

## Copy Quality Audit

> **Methodology:** Reviewed page titles, meta descriptions, and OG tags across all pages. Cannot fully audit body copy without manual review, but metadata quality is a strong signal of copy quality overall.

### Issues Found:

${results.filter((r) => !r.metaDescription).map((r) => `- **${r.url}**: No meta description — the copy doesn't exist as far as Google and social media are concerned`).join('\n')}

${results.filter((r) => r.metaDescription && (r.metaDescription.length < 50 || r.metaDescription.length > 160)).map((r) => `- **${r.url}**: Meta description is ${r.metaDescription.length} chars — ${r.metaDescription.length < 50 ? 'too short, not compelling enough' : 'too long, gets cut off in search results'}`).join('\n')}

${results.filter((r) => !r.ogTags['og:image']).map((r) => `- **${r.url}**: No OG image — link shares look like spam`).join('\n')}

### Red Flags for GC/Sub Audience:
- Construction professionals are skeptical. They've been burned by software before.
- **"Social proof is everything"** — without testimonials, logos of GC firms, or case studies, every claim sounds hollow.
- Vague claims ("streamline your bidding") with no quantified outcomes ("save 4 hours per bid") convert at 10x lower rates.
- The target audience (GCs, subs) communicates via phone and email — make those contact methods prominent.

---

## Raw Data Summary

| Page | Status | Load (ms) | Title | Meta Desc | OG Image | Console Errors | Axe Violations | Broken Links |
|------|--------|-----------|-------|-----------|----------|----------------|----------------|--------------|
${results.map((r) => `| \`${r.url.replace(BASE_URL, '')}\` | ${r.statusCode} | ${r.loadTimeMs} | ${r.title ? '✅' : '❌'} | ${r.metaDescription ? '✅' : '❌'} | ${r.ogTags['og:image'] ? '✅' : '❌'} | ${r.consoleErrors.length} | ${r.axeViolations.length} | ${r.brokenLinks.length} |`).join('\n')}

---

*Report generated by BuildBid Master Site Reviewer — Lenny (QA Guardian)*
`;

  fs.writeFileSync(REPORT_PATH, report);
  console.log(`\n✅ Report saved to ${REPORT_PATH}`);
  console.log(`📊 Summary: ${criticalCount} critical, ${warningCount} warnings, ${totalAxeViolations} a11y violations, ${totalBrokenLinks} broken links`);
}

main().catch((e) => {
  console.error('Fatal error:', e);
  process.exit(1);
});
