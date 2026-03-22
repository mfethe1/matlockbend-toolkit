import Link from 'next/link';

import { Button } from '@/components/ui/button';

export function BookDemoModal() {
  return (
    <Button asChild size="xl" variant="outline">
      <Link href="/contact">Book demo</Link>
    </Button>
  );
}
