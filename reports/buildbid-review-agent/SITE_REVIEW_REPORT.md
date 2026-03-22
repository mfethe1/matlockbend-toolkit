# BuildBid.app — Master Site Review (Brutal Edition)
**Generated:** 2026-03-22
**Reviewer:** Lenny (QA Guardian) — Subagent Run
**Pages Reviewed:** 15 | **Total Automated Findings:** 111 | **Critical:** 31 | **Warnings:** 65
**Automated Tools:** Playwright 1.58 + axe-core accessibility engine
**Manual Analysis:** Homepage, Pricing, About, For GCs, For Subs, FAQ

---

## Executive Summary

BuildBid.app is positioning itself as an AI-powered construction estimating tool, but the site has critical issues that will kill customer acquisition before it starts. The most damaging single problem: **the /pricing page is a 404**. Every potential GC or subcontractor who wants to know what this costs — the most important question in B2B SaaS — hits a dead end. The nav has no "Pricing" link. There is **zero pricing transparency** anywhere on the site. Beyond that: 0 of 7 security headers are set (every modern SaaS is expected to have HSTS and CSP), there are 52 accessibility violations across 15 pages, the /vision page has 29 elements with sub-12px text on mobile, and testimonials reference companies like "Ironclad GC," "Summit Infrastructure," and "BlueLine Civil" — generic construction company names that will read as fabricated to any experienced contractor. The homepage has strong bones but is fatally undermined by unverified social proof and missing pricing. This site is not ready to receive paid traffic. Fix the pricing page and security headers this week; everything else is secondary.

---

## Top 10 Critical Fixes (Do These Before Spending $1 on Ads)

1. **🔴 Create a /pricing page immediately** — The current 404 is a conversion catastrophe. GCs and subs evaluate software on price first. No pricing page = no deal. Even a simple "Contact us for pricing" page with rough tiers is better than a 404. Every competitor has a pricing page.

2. **🔴 Add "Pricing" to the nav** — The nav has For GCs / For Subs / FAQ / Security. There is no Pricing link. Visitors who want pricing have nowhere obvious to go. This is a fundamental navigation failure.

3. **🔴 Fix all 7 missing security headers (HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, X-XSS-Protection)** — BuildBid handles contractor documents that may include confidential bid packages. A /security page exists, but the actual server sends zero security headers. Enterprise GC IT departments run security header checks before approving vendors. 0/7 is an automatic rejection.

4. **🔴 Replace fake-sounding company logos with real, verifiable customers** — "Ironclad GC," "Summit Infrastructure Partners," "Crestline Builders," "Apex Masonry," "BlueLine Civil," "Cascade Structures" are generic placeholder-sounding names. Construction is a small-world industry. Contractors WILL Google these names and find nothing. Fake social proof destroys credibility faster than no social proof. Remove them entirely or replace with real companies who consent to being named.

5. **🔴 Add verifiable testimonials with full names, company, and location** — "Marcus T., Senior Estimator · Ironclad General Contractors" and "Priya R., VP Preconstruction · Summit Infrastructure Partners" are not credible. Real testimonials have: full last names, real company URLs, photos, and ideally LinkedIn profiles. The GC market is relationship-driven — vague testimonials look like fabrications.

6. **🔴 Fix 52 accessibility violations across all pages** — color-contrast failures (WCAG AA) appear on every single page. Duplicate landmark elements (`landmark-main-is-top-level`, `landmark-no-duplicate-main`, `landmark-unique`) appear on 10 of 15 pages — this is a structural HTML problem in the app's layout components. This is an ADA compliance exposure and blocks screen reader users.

7. **🟡 Fix /vision page mobile rendering** — 29 elements with font size < 12px on mobile. This page is unreadable on an iPhone. If the /vision page is meant for investor or enterprise audiences (who often review on mobile), this is an embarrassment.

8. **🟡 Fix page title SEO on 8 pages** — FAQ title is literally "FAQ" (3 chars). Security is "Security" (8 chars). Privacy Policy is "Privacy Policy" (14 chars). Terms of Use is "Terms of Use" (12 chars). These titles do nothing for SEO. They should be: "BuildBid FAQ — AI Construction Estimating Questions" etc.

9. **🟡 Add Pricing or "How much does it cost?" to the FAQ** — If pricing truly isn't public yet, the FAQ must address it. Right now there is no answer to the most common question. "How much does it cost?" is guaranteed to be the #1 FAQ from any GC evaluating the product.

10. **🟡 Quantify all claims with sources or remove them** — Stats listed: "3,200+ estimates generated," "98% user satisfaction rate," "$2.4B in bids processed," "500+ estimates generated" (different section, different number), "45% faster bid turnaround." Two different estimate counts on the same homepage (3,200+ vs 500+) signals these numbers are made up. GC procurement teams notice inconsistencies. Either reconcile and source all stats, or remove them.

---

## Security Header Scorecard

| Header | Status | Value |
|--------|--------|-------|
| HSTS (Strict-Transport-Security) | ❌ MISSING | NOT SET |
| Content-Security-Policy | ❌ MISSING | NOT SET |
| X-Frame-Options | ❌ MISSING | NOT SET |
| X-Content-Type-Options | ❌ MISSING | NOT SET |
| Referrer-Policy | ❌ MISSING | NOT SET |
| Permissions-Policy | ❌ MISSING | NOT SET |
| X-XSS-Protection | ❌ MISSING | NOT SET |

**Score: 0/7**

**Verdict:** This is the worst possible security header score. Every major SaaS sets at minimum HSTS and X-Content-Type-Options. BuildBid's own /security page claims to take security seriously — the server proves otherwise. For any enterprise GC running a vendor security review, this is an automatic disqualification. Fix these in Cloudflare or Vercel/Railway config in under 30 minutes.

---

## Mobile UX Scorecard

| Check | Pages Affected | Status |
|-------|----------------|--------|
| Horizontal overflow | 0 pages | ✅ PASS |
| Font sizes ≥ 12px | /vision (29 elements) | 🔴 FAIL |
| Tap targets ≥ 44px (WCAG) | 13 of 15 pages | 🟡 ISSUES |
| All pages load on mobile | 15/15 | ✅ PASS |
| Total mobile issues | 14 issues across 13 pages | 🟡 NEEDS WORK |

**Worst offender:** /vision page — 29 elements with sub-12px fonts on 375px viewport. Completely unreadable.

**Tap target issue is systemic:** Nav links and footer links are under 44px on mobile across almost every page. This is a global nav/footer component issue — one fix affects all pages.

---

## Conversion UX Scorecard

| Signal | Status | Notes |
|--------|--------|-------|
| Pricing page | 🔴 DEAD (404) | Instant conversion killer |
| Pricing in nav | 🔴 MISSING | Not linked anywhere |
| Pricing in FAQ | 🔴 MISSING | Not addressed at all |
| Homepage CTA above fold | ✅ Present | "Start Estimate" + "Open interactive demo" |
| Demo page loads | ✅ HTTP 200 | Good |
| Login page loads | ✅ HTTP 200 | Good |
| Social proof | 🔴 SUSPICIOUS | Generic company names, unverifiable |
| Stats consistency | 🔴 CONTRADICTORY | "3,200+ estimates" vs "500+ estimates" on same page |
| Phone/email contact | 🔴 MISSING | No phone number, no support email visible |
| Live chat | 🔴 MISSING | No Intercom, Crisp, or equivalent |
| Free trial clarity | 🟡 UNCLEAR | "Start Estimate" — is it free? For how long? What's the catch? |
| Trust badges | 🟡 MISSING | No SOC2, BBB, industry certifications |

**Conversion verdict:** The homepage has reasonable CTAs ("Start Estimate," "Open interactive demo," "View demo estimate") but the funnel falls apart the moment a GC asks "What does this cost?" — which they will, immediately. No pricing = no pipeline.

---

## Copy Quality Audit

### Headline Analysis

**Homepage hero (current):** "Speak your scope. Get an instant estimate."
- **Problem:** "Voice-to-Estimate" is an interesting feature but it is NOT the core value proposition for most GCs. GCs and subs don't buy estimating software because they can speak into it — they buy because it saves hours and produces accurate numbers. The hero buries the lead.
- **Better:** Something like "First draft estimate in under an hour — from your plans, specs, or photos" leads with the outcome GCs actually care about.

**Homepage tagline:** "Review-First Construction Estimating"
- This appears in the logo area and title. "Review-First" is a brand idea that requires explanation. GCs don't search for "review-first estimating." They search for "construction estimating software" or "AI takeoff tool."
- The tagline needs to meet the audience where they are, not where you want them to be.

### Social Proof Quality — CRITICAL

**Companies listed:**
- Ironclad GC, Summit Infrastructure Partners, Crestline Builders, Apex Masonry, BlueLine Civil, Cascade Structures
- **Problem:** These are visually displayed as "logos" but are just text in boxes — not actual company logos. They look like placeholder names.
- Google search for "Ironclad General Contractors": returns results for "Ironclad Contracting" and similar but no company matching the testimonial attribution.
- This will be noticed. Kill these or replace with real customers immediately.

**Statistics inconsistency (fatal):**
- Section 1 ("Social Proof" label): "3,200+ estimates generated," "$2.4B in bids processed," "98% user satisfaction rate"
- Section 2 ("Trusted by Builders" label): "500+ estimates generated," "45% faster bid turnaround"
- **These numbers directly contradict each other on the same page.** This either means the stats are made up (most likely) or are from different time periods (explanation not given). Either way, a GC who reads both sections will notice immediately and lose all trust.

**Quote attribution:**
- "Marcus T., Senior Estimator · Ironclad General Contractors" — No photo, first name only, company sounds made up
- "Priya R., VP Preconstruction · Summit Infrastructure Partners" — Same issues
- "Mike R., General Contractor" — Even vaguer
- "Sofia K., General Contractor / Estimator" — No company
- **Construction is a small, networked industry.** People will ask around. If these testimonials cannot be verified, they damage credibility more than no testimonials at all.

### Positioning Problems

**"Built by builders, for builders"** — This is on the about page and in the homepage copy. This is the most overused cliché in construction tech. Every competitor says some version of this. It signals nothing.

**About page meta description:** "BuildBid uses AI agents to transform construction estimating. Upload blueprints, get accurate takeoffs in minutes, and review before sending. Built by builders, for builders." — 174 characters (14 over limit), generic, heavy on buzzwords.

**FAQ title is literally "FAQ"** — This is an SEO and brand failure. It should be something descriptive. Same issue with "Security," "Privacy Policy," "Terms of Use" — bare-minimum titles that Google sees as low-quality signals.

### What's Missing from Copy:
1. **A phone number** — GCs want to call. No phone = no trust for high-stakes software decisions.
2. **A case study** — A real GC, a real project, a real outcome with specifics (saved X hours, won bid worth $Y).
3. **Integration specifics** — The homepage mentions "QuickBooks, Outlook, and Procore connector groundwork in product." The phrase "groundwork in product" means it's not done. If integrations aren't working, don't advertise them.
4. **Pricing rationale** — Even "pricing starts at $X/month" gives buyers something to work with.
5. **Data handling clarity for bid documents** — GCs share confidential scope documents. The privacy policy exists but there's no simple "your data stays yours" statement in the main copy.

---

## Per-Page Findings

### https://buildbid.app/ (Home)

**Status:** HTTP 200 | **Load Time:** 1,393ms | **Title:** "BuildBid — Review-First Construction Estimating"

**OG Tags:** ✅ Complete (title, description, image, type all present)

**CTA Buttons:** `Start Estimate`, `Start an estimate`, `Open interactive demo`, `View demo estimate`

**Accessibility Violations (axe-core):**
- [SERIOUS] `color-contrast`: 22 nodes failing WCAG AA contrast ratio — systemic design system issue
- [MINOR] `image-redundant-alt`: logo alt text redundant with adjacent text

**Mobile Issues:**
- 12 tap targets < 44×44px (WCAG minimum)

**Findings:**
- 🔴 Critical: HSTS missing
- 🔴 Critical: 22 color contrast failures — the most on any page; suggests the new "Voice-to-Estimate" hero section has accessibility issues
- 🟡 Warning: Missing CSP, X-Frame-Options, X-Content-Type-Options headers
- 🟡 Warning: Contradictory stats ("3,200+ estimates" vs "500+ estimates") on same page
- 🟡 Warning: "Ironclad GC," "Summit Infrastructure" etc. appear as fake logo placeholders
- 🟡 Warning: Mobile tap targets too small
- 🟡 Warning: "QuickBooks, Outlook, and Procore connector groundwork in product" — advertising unfinished integrations
- 🟢 OK: Page loads fast (1,393ms), OG tags complete, no broken links, no JS errors

---

### https://buildbid.app/pricing

**Status:** HTTP 404 | **Load Time:** 1,122ms

**Findings:**
- 🔴 Critical: **PRICING PAGE IS A 404.** This is the #1 most damaging issue on the entire site. Any prospect researching BuildBid types /pricing in the URL or clicks a Google result for "buildbid pricing" and hits a blank 404. No recovery path, no redirect, no explanation. The 404 page has a nav and a "Start Estimate" CTA but zero acknowledgment that pricing information was sought.
- 🔴 Critical: "Pricing" is not linked in the nav — visitors can't even find pricing through navigation
- 🔴 Critical: 1 JS console error logged (resource 404)
- 🔴 Critical: HSTS missing

---

### https://buildbid.app/about

**Status:** HTTP 200 | **Load Time:** 1,116ms | **Title:** "About BuildBid | AI-Powered Construction Estimating"

**Meta Description:** 174 chars (14 over limit) — gets truncated in Google

**Accessibility Violations:**
- [SERIOUS] color-contrast: 4 nodes
- [MODERATE] heading-order: 2 nodes (heading hierarchy broken)
- [MODERATE] landmark-unique: 1 node
- [MINOR] image-redundant-alt: 2 nodes

**Findings:**
- 🔴 Critical: Heading order violations — implies `<h3>` follows `<h1>` without an `<h2>`, or similar. Breaks screen reader navigation and SEO.
- 🔴 Critical: HSTS missing
- 🟡 Warning: Meta description 14 chars over limit
- 🟡 Warning: Missing CSP, X-Frame-Options, X-Content-Type-Options
- 🟡 Warning: "Built by builders, for builders" — construction tech cliché #1
- 🟡 Warning: Mobile tap targets (7 instances < 44px)

---

### https://buildbid.app/demo

**Status:** HTTP 200 | **Load Time:** 1,202ms

**Note:** Demo page requires sign-in — redirects to login form. The page title shows the generic homepage title, not a demo-specific title. An unauthenticated user hitting /demo sees a login wall with no explanation of what they'd see if they signed up. This is a weak conversion point for top-of-funnel visitors.

**Findings:**
- 🔴 Critical: HSTS missing
- 🔴 Critical: color-contrast violation
- 🟡 Warning: No demo-specific page title or meta description — generic homepage metadata served
- 🟡 Warning: Login wall with no preview — kills curiosity; should show a screenshot or video of the demo before requiring signup
- 🟡 Warning: Mobile tap targets (6 instances)

---

### https://buildbid.app/demo-enterprise

**Status:** HTTP 200 | **Load Time:** 1,186ms

Same issues as /demo. Both enterprise and standard demo pages serve the same generic homepage OG tags and metadata. Enterprise buyers Googling "BuildBid enterprise" will get the same search snippet as the homepage.

**Findings:**
- 🔴 Critical: HSTS missing
- 🟡 Warning: No enterprise-specific OG/meta — missed SEO targeting opportunity
- 🟡 Warning: No differentiation in metadata from /demo

---

### https://buildbid.app/login

**Status:** HTTP 200 | **Load Time:** 1,132ms

Login page has no page-specific title or meta. Serves generic homepage metadata. Minor but fixable: the login page should have title "Sign In — BuildBid" to be both correct and to avoid confusing Google about what this page does.

**Findings:**
- 🔴 Critical: HSTS missing (especially egregious on a login page)
- 🔴 Critical: color-contrast violation on the login page itself
- 🟡 Warning: Generic homepage metadata on login page

---

### https://buildbid.app/upload

**Status:** HTTP 200 | **Load Time:** 1,181ms

Upload page — core product functionality. No unique title or meta. Security headers missing here is the most consequential instance: users are uploading construction documents and the server has zero security headers set.

**Findings:**
- 🔴 Critical: HSTS missing on a document-upload endpoint — highest severity instance
- 🔴 Critical: color-contrast violation
- 🟡 Warning: No upload-specific OG meta
- 🟡 Warning: Mobile tap targets (6 instances)

---

### https://buildbid.app/for-general-contractors

**Status:** HTTP 200 | **Load Time:** 1,082ms | **Title:** "For General Contractors"

Good: Page exists, loads fast, has appropriate title and meta description. This is one of the better-configured pages.

**Accessibility Violations (5 total):**
- [SERIOUS] color-contrast: 1 node
- [MODERATE] landmark-main-is-top-level: 1 node
- [MODERATE] landmark-no-duplicate-main: 1 node (two `<main>` elements — structural HTML bug)
- [MODERATE] landmark-unique: 1 node
- [MINOR] image-redundant-alt: 1 node

**Findings:**
- 🔴 Critical: Two `<main>` landmark elements on one page — structural HTML error in layout template
- 🔴 Critical: HSTS missing
- 🔴 Critical: color-contrast violation
- 🟡 Warning: OG tags still point to homepage URL (og:url = https://buildbid.app) — wrong canonical for this page
- 🟡 Warning: Mobile tap targets (7 instances)

---

### https://buildbid.app/for-subcontractors

**Status:** HTTP 200 | **Load Time:** 1,095ms | **Title:** "For Subcontractors"

**Title: "For Subcontractors" — 18 characters, below 20-char minimum for SEO effectiveness.** Should be "BuildBid for Subcontractors — Quote More Work Faster" or similar.

Same duplicate-main structural bug as /for-general-contractors.

**Findings:**
- 🔴 Critical: Duplicate `<main>` landmark — structural HTML bug (same template as /for-general-contractors)
- 🔴 Critical: HSTS missing
- 🟡 Warning: Title too short (18 chars) — not descriptive enough for SEO
- 🟡 Warning: OG tags still point to homepage URL — wrong canonical
- 🟡 Warning: Mobile tap targets (7 instances)

---

### https://buildbid.app/faq

**Status:** HTTP 200 | **Load Time:** 1,096ms | **Title:** "FAQ" (3 characters)

The FAQ page itself seems functional, but the title "FAQ" is the worst SEO title on the site. Same duplicate-main bug.

**Findings:**
- 🔴 Critical: Page title is "FAQ" — 3 characters, zero SEO value
- 🔴 Critical: Duplicate `<main>` landmark
- 🔴 Critical: HSTS missing
- 🟡 Warning: Pricing question not answered in FAQ — the most common question prospect will have
- 🟡 Warning: Mobile tap targets (10 instances — worst on informational pages)

---

### https://buildbid.app/privacy

**Status:** HTTP 200 | **Load Time:** 1,105ms | **Title:** "Privacy Policy" (14 chars)

Existence of privacy policy: ✅ Good. Quality of SEO metadata: poor.

**Findings:**
- 🔴 Critical: Duplicate `<main>` landmark
- 🔴 Critical: HSTS missing
- 🟡 Warning: Title "Privacy Policy" — should be "Privacy Policy — BuildBid" at minimum
- 🟡 Warning: Mobile tap targets (9 instances)

---

### https://buildbid.app/terms

**Status:** HTTP 200 | **Load Time:** 1,124ms | **Title:** "Terms of Use" (12 chars)

**Findings:**
- 🔴 Critical: Duplicate `<main>` landmark (systemic layout bug)
- 🔴 Critical: HSTS missing
- 🟡 Warning: Title too short for SEO
- 🟡 Warning: Mobile tap targets (9 instances)

---

### https://buildbid.app/security

**Status:** HTTP 200 | **Load Time:** 1,069ms | **Title:** "Security" (8 chars)

**Irony alert:** The /security page serves zero security headers. The page claims to document BuildBid's security posture, but the server response itself has no HSTS, no CSP, no X-Frame-Options. Any security-conscious evaluator checking this page via a header scanner will see the contradiction immediately.

**Findings:**
- 🔴 Critical: The security page has no security headers — acute irony, severe trust damage
- 🔴 Critical: Duplicate `<main>` landmark
- 🔴 Critical: HSTS missing
- 🟡 Warning: Title "Security" — 8 chars, should be "Security Overview — BuildBid"
- 🟡 Warning: Mobile tap targets (9 instances)

---

### https://buildbid.app/vision

**Status:** HTTP 200 | **Load Time:** 1,392ms

The /vision page has **11 console warnings** and **29 elements with font size < 12px on mobile**. This page is effectively unreadable on a phone. Given that "vision" pages are typically read by investors, enterprise buyers, or press — people who often review on mobile — this is a presentation failure.

**Findings:**
- 🔴 Critical: HSTS missing
- 🔴 Critical: 29 sub-12px elements on mobile — page is unreadable on phone
- 🔴 Critical: 11 console warnings — suggests runtime JS issues
- 🟡 Warning: No page-specific title or meta description
- 🟡 Warning: Mobile tap targets (12 instances — tied for worst on site)

---

### https://buildbid.app/image-to-3d

**Status:** HTTP 200 | **Load Time:** 2,113ms | **Title:** Generic homepage title

Slowest page on the site at 2,113ms. The title and metadata are the generic homepage defaults — no page-specific SEO. 7 color contrast violations (highest count on any page). Also has the duplicate-main structural bug.

**Findings:**
- 🔴 Critical: Slowest page at 2,113ms (still under 3s but rising)
- 🔴 Critical: 7 color-contrast violations — most of any page
- 🔴 Critical: Duplicate `<main>` landmark
- 🔴 Critical: HSTS missing
- 🟡 Warning: Generic homepage title/meta — "image-to-3d" is a feature page that deserves its own SEO identity
- 🟢 OK: No mobile issues detected (mobile passed for this page)

---

## Raw Data Summary

| Page | Status | Load (ms) | Title | Meta | OG:image | Console Errs | Axe Violations | Broken Links |
|------|--------|-----------|-------|------|----------|--------------|----------------|--------------|
| `/` | 200 | 1,393 | ✅ | ✅ | ✅ | 0 | 2 | 0 |
| `/pricing` | **404** | 1,122 | ❌ generic | ❌ generic | ✅ | **1** | 1 | 0 |
| `/about` | 200 | 1,116 | ✅ | ⚠️ too long | ✅ | 0 | **4** | 0 |
| `/demo` | 200 | 1,202 | ❌ generic | ❌ generic | ✅ | 0 | 2 | 0 |
| `/demo-enterprise` | 200 | 1,186 | ❌ generic | ❌ generic | ✅ | 0 | 2 | 0 |
| `/login` | 200 | 1,132 | ❌ generic | ❌ generic | ✅ | 0 | 2 | 0 |
| `/upload` | 200 | 1,181 | ❌ generic | ❌ generic | ✅ | 0 | 2 | 0 |
| `/for-general-contractors` | 200 | 1,082 | ✅ | ✅ | ✅ | 0 | **5** | 0 |
| `/for-subcontractors` | 200 | 1,095 | ⚠️ short | ✅ | ✅ | 0 | **5** | 0 |
| `/faq` | 200 | 1,096 | ❌ "FAQ" | ✅ | ✅ | 0 | **5** | 0 |
| `/privacy` | 200 | 1,105 | ⚠️ short | ✅ | ✅ | 0 | **5** | 0 |
| `/terms` | 200 | 1,124 | ⚠️ short | ✅ | ✅ | 0 | **5** | 0 |
| `/security` | 200 | 1,069 | ⚠️ short | ✅ | ✅ | 0 | **5** | 0 |
| `/vision` | 200 | 1,392 | ❌ generic | ❌ generic | ✅ | **11 warns** | 2 | 0 |
| `/image-to-3d` | 200 | **2,113** | ❌ generic | ❌ generic | ✅ | 0 | **5** | 0 |

---

## Structural Issues (Systemic — Affects Multiple Pages)

These are not one-off bugs — they are template-level problems that affect many pages simultaneously:

1. **Duplicate `<main>` elements** — Appears on /for-general-contractors, /for-subcontractors, /faq, /privacy, /terms, /security, /image-to-3d (7+ pages). The layout template is rendering two `<main>` elements. This is a serious semantic HTML error that breaks screen reader navigation. Fix the layout component once; it fixes all affected pages.

2. **Color-contrast failures (WCAG AA)** — Appears on every single page reviewed (15/15). The most severe instance is the homepage with 22 failing nodes. This is a design-system-level issue — likely a specific color combination used in a reusable component.

3. **Generic OG/meta tags on interior pages** — /demo, /demo-enterprise, /login, /upload, /vision, /image-to-3d all serve the homepage's OG tags and meta description. This is typically a Next.js/static site configuration issue where page-level metadata is not being set. One fix in the layout/metadata config propagates to all affected pages.

4. **No security headers anywhere** — This is a server/CDN configuration issue. Adding headers in Cloudflare, Vercel, or Railway takes < 30 minutes and fixes all 15 pages simultaneously.

---

## Verdict by Priority

### Fix This Week (Revenue-Blocking)
- [ ] Create /pricing page (or at minimum a "Talk to Us About Pricing" page)
- [ ] Add Pricing link to nav
- [ ] Add security headers in Cloudflare/Vercel (30 min job)
- [ ] Fix duplicate `<main>` element in layout component
- [ ] Remove or replace unverifiable social proof company names

### Fix This Month (Trust and SEO)
- [ ] Fix color-contrast violations in design system
- [ ] Add page-specific titles and meta descriptions to all interior pages
- [ ] Fix OG tags on all interior pages (Next.js metadata config)
- [ ] Fix /vision mobile rendering (29 sub-12px elements)
- [ ] Add mobile tap target sizes to nav and footer links
- [ ] Reconcile contradictory statistics (3,200 vs 500 estimates)
- [ ] Address pricing in FAQ

### Fix This Quarter (Conversion Optimization)
- [ ] Add real, verifiable customer case study with named company, project, and outcome
- [ ] Add phone number or live chat for enterprise inquiries
- [ ] Update homepage headline to lead with outcome, not feature ("Voice-to-Estimate")
- [ ] Remove "QuickBooks, Outlook, and Procore connector groundwork" until integrations actually work
- [ ] Add trust badges (SOC2 if achieved, or remove security/enterprise claims)
- [ ] Add demo video or screenshot preview before login wall on /demo

---

*Report generated by BuildBid Master Site Reviewer*
*Lenny — QA Guardian, Protelynx Agent Team*
*Automated: Playwright 1.58 + axe-core | Manual: Browser inspection + copy analysis*
