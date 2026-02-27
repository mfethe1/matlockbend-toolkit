# Leteligence Website — Build Spec

## Overview
Build a complete marketing website for "Leteligence" — an earthwork data platform for construction, mining, surveying, and civil engineering industries. Based on Figma design at: https://www.figma.com/design/iQj9aY8plZiw0CRvvfL7ep/Leteligence-Final-Website

## Tech Stack
- Next.js 14+ (App Router)
- TypeScript
- Tailwind CSS
- Deploy to Railway
- NO Google indexing (robots.txt disallow all + meta noindex on every page)

## Design System
- **Background**: Dark theme — primary bg is near-black (#0A0A0A to #1A1A1A), with dark green gradient sections
- **Accent color**: Lime/yellow (#D4E157 or #C5D631) — used for CTAs, highlights, section labels
- **Text**: White (#FFFFFF) for headings, light gray (#A0A0A0) for body text
- **Font**: Clean sans-serif (use Inter or similar)
- **Cards**: Dark cards with subtle borders, rounded corners
- **Buttons**: Yellow/lime filled buttons with dark text for primary CTA ("Request a Demo"), outlined buttons for secondary

## Pages

### 1. Homepage (/)
**Header/Nav:**
- Leteligence logo (green diamond icon + "Leteligence" text) — top left
- Desktop nav: Platform | Industries | Solutions | Resources | Pricing | Contact Us
- Mobile: hamburger menu

**Hero Section:**
- Dark green gradient background with soil/earth texture overlay on left side
- Heading: "Down to Earth Data" (large, bold, white)
- Subheading: "Finally, an earthwork app that thinks like a contractor."
- Yellow "Request a Demo" button
- Below: laptop mockup showing platform UI (use a placeholder dark UI screenshot with map/layers panel)

**Features Section: "Features Fit for the Field"**
- Section heading with description
- Feature cards/items showing platform capabilities
- "See Platform Overview" yellow button

**Stats Bar (between sections):**
- Show metrics like: Shrink & Swell Adjustment, Linear Footage, Area
- Dark background strip

**Customer Stories Section:**
- Heading: "Customer Stories"
- Subheading: "From massive land projects to single-lot builds, here's how Leteligence transforms the way you handle earthwork — one site at a time."
- Testimonial cards (3-4) with:
  - Quote text (lorem ipsum placeholder is fine)
  - Author name (e.g., "Jane Smith")
  - Position / Company name
  - "Case Study >" link
- Yellow "Read More Stories" button

**Impacting Your Industry Section:**
- Heading: "Impacting Your Industry"
- Subheading: "Every earthmoving industry is improved by the Leteligence workflow revolution."
- Accordion-style list:
  - **CONSTRUCTION** (expanded by default): "Stay on grade, cut waste, and keep your site moving with real-time earthwork data at your fingertips." + "Learn More >" + construction truck image
  - **MINING** (collapsed)
  - **WASTE MANAGEMENT** (collapsed)
  - **SURVEYING** (collapsed)
  - **CIVIL ENGINEERING** (collapsed)
- Each item expands to show description + image + "Learn More" link

**Solutions Section: "Solutions for Every Jobsite"**
- Heading: "Solutions for Every Jobsite"
- Subheading about cutting through complexity
- 4 cards in a row:
  - Earthwork Contractors (image of worker in hard hat)
  - Engineers & Surveyors (image of surveying equipment)
  - Homebuilders (image of residential construction)
  - Land Developers (image of land/development site)
- Each card has an overlay label

**CTA Section: "Experience the Future of Earthwork"**
- Dark background with construction/earthwork imagery
- Heading: "Experience the Future of Earthwork"
- Subheading about scheduling a demo
- "Request a Demo" button + "Request a Demo >" text link

**Footer:**
- Leteligence logo
- Navigation links organized in columns
- Copyright notice

### 2. Platform Page (/platform)
- Hero with "Platform" label
- Stats: "0.1" (accuracy), "10x" (speed), "100%" (coverage)
- Sections: Real-Time Data for the Real World, Elevation, Cut Fill, Linear Footage, Area, Shrink & Swell Adjustment
- Each section has a description and a platform screenshot/mockup
- "See the App in Action" CTA

### 3. Industries Pages (/industries/[slug])
Main industries page + sub-pages:
- /industries/construction — "Construction" hero, detailed features for construction industry
- /industries/mining
- /industries/waste-management
- /industries/surveying
- /industries/civil-engineering

Each industry page should have:
- Hero with industry name and background image
- Description of how Leteligence helps that industry
- Key features/benefits
- CTA to request demo

### 4. Solutions Pages (/solutions/[slug])
- /solutions/earthwork-contractors
- /solutions/engineers-surveyors
- /solutions/homebuilders
- /solutions/land-developers

### 5. Resources Page (/resources)
- Blog/resources listing page (placeholder)

### 6. Pricing Page (/pricing)
- Pricing tiers (placeholder content)

### 7. Contact Us Page (/contact)
- Contact form: Name, Email, Company, Phone, Message
- Form should POST to a backend API endpoint
- Show success/error states

## Backend Integration
- Contact form API endpoint (/api/contact) — store submissions (use a simple JSON file or SQLite for MVP, or just log to console)
- Demo request form — same pattern
- All form data should be stored server-side

## SEO / Indexing
- robots.txt: Disallow all crawlers
- Every page: <meta name="robots" content="noindex, nofollow">
- No sitemap.xml

## Responsive Design
- Mobile-first responsive (the Figma shows both mobile and desktop layouts)
- Breakpoints: mobile (<768px), tablet (768-1024px), desktop (>1024px)
- Mobile nav: hamburger menu with slide-out drawer

## Images
- Use high-quality construction/earthwork stock photos from Unsplash
- Placeholder images for platform screenshots (dark UI mockup with map)
- Optimize with Next.js Image component

## Deployment Notes
- Railway deployment via `railway up` or connected GitHub repo
- Environment: Node.js
- Port: use process.env.PORT || 3000
