import React, { useState } from 'react';
import { Card, Button, Input, Spinner } from '@jira-flow/ui';

export const PromptToUI = () => {
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [code, setCode] = useState<string | null>(null);

  const handleGenerate = async () => {
    setLoading(true);
    // Simulate LLM generation
    setTimeout(() => {
      setCode(`<div className="p-4 border rounded shadow-sm bg-white">\n  <h3 className="text-lg font-bold">${prompt || 'Generated Component'}</h3>\n  <p className="text-gray-600 mt-2">AI generated UI ready for integration.</p>\n</div>`);
      setLoading(false);
    }, 1500);
  };

  return (
    <Card className="w-full max-w-2xl p-6 mx-auto mt-8">
      <h2 className="text-xl font-semibold mb-4 text-slate-800">Prompt to UI Generator 🪄</h2>
      <div className="flex gap-2 mb-4">
        <Input 
          value={prompt} 
          onChange={(e) => setPrompt(e.target.value)} 
          placeholder="Describe a component (e.g., 'Pricing card with 3 tiers')" 
          className="flex-1"
        />
        <Button onClick={handleGenerate} disabled={loading || !prompt}>
          {loading ? <Spinner size="sm" className="mr-2" /> : 'Generate'}
        </Button>
      </div>
      
      {code && (
        <div className="mt-6 border rounded bg-slate-900 p-4 relative">
          <div className="absolute top-2 right-2 text-xs text-slate-400">React / Tailwind</div>
          <pre className="text-sm text-green-400 overflow-x-auto whitespace-pre-wrap">
            {code}
          </pre>
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="outline" size="sm" onClick={() => navigator.clipboard.writeText(code)}>Copy Code</Button>
            <Button size="sm">Push to Branch</Button>
          </div>
        </div>
      )}
    </Card>
  );
};
