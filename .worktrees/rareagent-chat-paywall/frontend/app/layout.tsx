import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Providers } from '@/components/providers';
import { Toaster } from '@/components/ui/toaster';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'JiraFlow - AI-Powered Jira Automation',
  description: 'Automate your Jira workflows with AI. Intelligent ticket triage, automatic assignments, and smart analytics.',
  keywords: ['Jira', 'automation', 'AI', 'ticket management', 'workflow'],
  authors: [{ name: 'JiraFlow Team' }],
  openGraph: {
    title: 'JiraFlow - AI-Powered Jira Automation',
    description: 'Automate your Jira workflows with AI',
    url: 'https://jiraflow.dev',
    siteName: 'JiraFlow',
    type: 'website',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={inter.className}>
        <Providers>
          {/* Skip to main content link for keyboard and screen reader users */}
          <a
            href="#main-content"
            className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-primary focus:text-primary-foreground focus:rounded-md focus:outline-none focus:ring-2 focus:ring-ring"
          >
            Skip to main content
          </a>
          {children}
          <Toaster />
        </Providers>
      </body>
    </html>
  );
}
