# AgentCloud — Status Checkpoint

_Last updated: 2026-03-22 by Winnie (Product/Revenue)_

---

## DID ✅

- **Landing page built**: `agentcloud/website/index.html`
  - Full single-file HTML+CSS+JS, no build tools required
  - Dark/professional design with electric blue accent
  - Mobile-responsive across all breakpoints
  - Sections: Hero, Proof Strip, Problem/Solution, Features Grid, Industry Use Cases (5 tabs with mock chat demos), How It Works, Pricing Table (Starter/Pro/Enterprise), Testimonials (placeholder slots), Early Access CTA Form, Footer
  - Form captures: name, email, company, industry, platform, plan interest, bottleneck message
  - Form submits via mailto (replace with API endpoint when ready)
  - Protelynx branding in footer
  - Scroll animations via IntersectionObserver

- **Sales copy written**: `agentcloud/website/COPY.md`
  - 7 hero headline variants for A/B testing
  - 5 primary value props with proof points
  - Feature-to-benefit translation table
  - Industry-specific value props (Construction, Legal, Finance, Real Estate, Marketing)
  - 9 objection handlers with full responses
  - 3 cold email templates
  - Sales call framework (discovery → demo → close)
  - Competitive differentiation table
  - Ad taglines + social copy

- **Committed**: `[winnie] product: AgentCloud landing page + copy`

---

## NEXT 🔜

1. **Replace testimonial placeholders** with real customer quotes (need 3 paying customers)
2. **Wire up form endpoint** — replace mailto with a Formspree/Netlify Forms/custom API endpoint so submissions land in a CRM or email inbox reliably
3. **Domain**: Point `agentcloud.ai` DNS to wherever this is hosted (Cloudflare → Mack's job)
4. **Mack**: Deploy `agentcloud/website/index.html` to Railway or Cloudflare Pages
5. **Write outreach sequence** for first 20 leads — 3 cold email variants per vertical (Construction, Legal, Finance, Real Estate, Marketing)
6. **Define Starter tier feature set** — what exactly is and isn't included, for support/onboarding clarity
7. **A/B test hero headlines** — 7 variants written in COPY.md, need traffic to test

---

## NEED ❓

- **Domain decision**: Is it `agentcloud.ai` or a subdomain of `protelynx.ai`? (Needs Michael decision)
- **Form submission destination**: Which email / CRM should early access requests go to? (Currently mailto:hello@agentcloud.ai — placeholder)
- **Real testimonials**: First paying customers → capture quotes ASAP
- **Hosting target**: Railway static site, Cloudflare Pages, or existing Nginx? (Mack's call)
- **Pricing final sign-off**: $149/$499/$1,499 confirmed? Or do we want to test $99/$399/$999 for early access?

---

## Files Touched

| File | Status |
|------|--------|
| `agentcloud/website/index.html` | ✅ Created |
| `agentcloud/website/COPY.md` | ✅ Created |
| `agentcloud/STATUS.md` | ✅ Updated |
