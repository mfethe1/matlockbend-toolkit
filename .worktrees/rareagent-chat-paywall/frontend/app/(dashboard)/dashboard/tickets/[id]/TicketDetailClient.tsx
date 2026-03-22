'use client';

import { useParams } from 'next/navigation';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function TicketDetailClient() {
  const params = useParams();
  const ticketId = params.id as string;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Ticket Details</h1>
          <p className="text-sm text-muted-foreground">Static demo view for ticket {ticketId}</p>
        </div>
        <Button asChild variant="outline">
          <Link href="/dashboard/tickets">Back to Tickets</Link>
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Demo Mode</CardTitle>
          <CardDescription>
            This static deployment renders a simplified ticket view. Full ticket details are available
            when connected to the live backend.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            API endpoint: <span className="font-mono">{process.env.NEXT_PUBLIC_API_URL}</span>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
