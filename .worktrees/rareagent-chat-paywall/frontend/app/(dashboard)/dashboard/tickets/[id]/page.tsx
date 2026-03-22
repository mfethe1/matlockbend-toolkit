import TicketDetailClient from './TicketDetailClient';

export function generateStaticParams() {
  return [{ id: 'sample-ticket' }];
}

interface TicketDetailPageProps {
  params: { id: string };
}

export default function TicketDetailPage({ params }: TicketDetailPageProps) {
  return <TicketDetailClient />;
}
