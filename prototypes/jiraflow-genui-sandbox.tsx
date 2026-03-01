import { useState } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Sparkles, Terminal } from 'lucide-react';

export default function GenUILiveDemo() {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<null | string>(null);
  const [loading, setLoading] = useState(false);

  const simulateGenUI = async () => {
    setLoading(true);
    // Simulate server action GenUI response
    setTimeout(() => {
      setResult('Created Jira Ticket: PROJ-102 "Implement Next.js auth"');
      setLoading(false);
    }, 1200);
  };

  return (
    <Card className="p-6 max-w-2xl mx-auto border-purple-500 shadow-xl">
      <div className="flex items-center gap-2 mb-4">
        <Sparkles className="text-purple-500" />
        <h2 className="text-xl font-bold">Try JiraFlow (Live Sandbox)</h2>
      </div>
      <div className="flex gap-2">
        <input 
          className="flex-1 p-2 border rounded font-mono text-sm"
          placeholder="e.g. Create a ticket to update the database schema..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <Button onClick={simulateGenUI} disabled={loading || !query}>
          {loading ? 'Thinking...' : 'Run'}
        </Button>
      </div>
      {result && (
        <div className="mt-4 p-4 bg-gray-900 text-green-400 font-mono rounded flex items-center gap-2">
          <Terminal size={16} />
          {result}
        </div>
      )}
    </Card>
  );
}
