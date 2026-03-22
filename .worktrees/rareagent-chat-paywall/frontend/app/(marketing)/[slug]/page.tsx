import Link from 'next/link';
import { notFound } from 'next/navigation';

const PLACEHOLDER_PAGES: Record<string, { title: string; description: string }> = {
  integrations: {
    title: 'Integrations',
    description: 'Native integrations are being finalized. Join early access and we will prioritize your stack.',
  },
  changelog: {
    title: 'Changelog',
    description: 'Product updates are now tracked internally and this public changelog is coming online soon.',
  },
  about: {
    title: 'About JiraFlow',
    description: 'Our mission and team story page is in progress. Reach out if you want to learn more today.',
  },
  blog: {
    title: 'JiraFlow Blog',
    description: 'Practical playbooks for AI-driven Jira operations are on the way.',
  },
  careers: {
    title: 'Careers',
    description: 'We are growing. Share your background and we will keep you posted on open roles.',
  },
  contact: {
    title: 'Contact',
    description: 'Need help now? Reach us directly and we will respond quickly.',
  },
  docs: {
    title: 'Documentation',
    description: 'Developer docs are being polished for public launch.',
  },
  api: {
    title: 'API Reference',
    description: 'The API reference is almost ready. We can provide private access on request.',
  },
  guides: {
    title: 'Guides',
    description: 'Step-by-step guides for setup and workflow automation are coming soon.',
  },
  support: {
    title: 'Support',
    description: 'Support center is under construction. For now, contact our team directly.',
  },
  privacy: {
    title: 'Privacy Policy',
    description: 'Our legal pages are currently being finalized and reviewed.',
  },
  terms: {
    title: 'Terms of Service',
    description: 'Our legal pages are currently being finalized and reviewed.',
  },
  security: {
    title: 'Security',
    description: 'Security documentation and trust center content are being prepared for publication.',
  },
};

export default function MarketingPlaceholderPage({ params }: { params: { slug: string } }) {
  const content = PLACEHOLDER_PAGES[params.slug];
  if (!content) return notFound();

  return (
    <section className="container py-20 md:py-28">
      <div className="mx-auto max-w-2xl text-center">
        <p className="text-sm font-medium text-primary">Coming soon</p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">{content.title}</h1>
        <p className="mt-4 text-muted-foreground">{content.description}</p>
        <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Link href="/register" className="inline-flex h-11 items-center justify-center rounded-md bg-primary px-6 text-sm font-medium text-primary-foreground hover:bg-primary/90">
            Start free trial
          </Link>
          <Link href="/contact" className="inline-flex h-11 items-center justify-center rounded-md border border-input bg-background px-6 text-sm font-medium hover:bg-accent hover:text-accent-foreground">
            Contact sales
          </Link>
        </div>
      </div>
    </section>
  );
}
