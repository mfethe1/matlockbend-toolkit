import Link from 'next/link';

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      {/* Left side - Form */}
      <main id="main-content" className="flex flex-col items-center justify-center p-8">
        <div className="w-full max-w-sm">
          <Link href="/" className="flex items-center space-x-2 mb-8">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
              <span className="text-lg font-bold text-primary-foreground">J</span>
            </div>
            <span className="text-xl font-bold">JiraFlow</span>
          </Link>
          {children}
        </div>
      </main>

      {/* Right side - Branding */}
      <div className="hidden lg:flex flex-col items-center justify-center bg-muted p-8">
        <div className="max-w-md text-center">
          <div className="mb-8">
            <div className="mx-auto h-24 w-24 rounded-2xl bg-primary/10 flex items-center justify-center">
              <div className="h-16 w-16 rounded-xl bg-primary flex items-center justify-center">
                <span className="text-4xl font-bold text-primary-foreground">J</span>
              </div>
            </div>
          </div>
          <h2 className="text-2xl font-bold mb-4">
            Automate your Jira workflow with AI
          </h2>
          <p className="text-muted-foreground">
            Join thousands of teams who save hours every week with intelligent
            ticket triage, automatic assignments, and smart analytics.
          </p>
          <div className="mt-8 flex justify-center gap-8 text-sm text-muted-foreground">
            <div>
              <div className="text-2xl font-bold text-foreground">10K+</div>
              <div>Teams</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-foreground">5M+</div>
              <div>Tickets</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-foreground">80%</div>
              <div>Time Saved</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
