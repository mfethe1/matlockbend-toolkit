import React, { useState } from 'react';

export default function GenUIDemoSandbox() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState(null);

  const simulateGenUI = (command) => {
    if (!command.trim()) {
      setError("Please enter a valid command.");
      return;
    }
    
    setError(null);
    setIsGenerating(true);
    setMessages(prev => [...prev, { role: 'user', content: command }]);
    
    setTimeout(() => {
      let uiComponent;
      const cmdLower = command.toLowerCase();
      
      if (cmdLower.includes('ticket') || cmdLower.includes('issue')) {
        uiComponent = (
          <div className="p-4 border border-blue-200 rounded-md bg-white shadow-sm transition-all hover:shadow-md">
            <div className="flex justify-between items-start mb-2">
              <h4 className="font-bold text-gray-900">Jira-001: {command}</h4>
              <span className="text-xs font-semibold px-2 py-1 bg-purple-100 text-purple-700 rounded-full">AI Generated</span>
            </div>
            <p className="text-sm text-gray-600 mb-3">Auto-categorized based on your prompt.</p>
            <div className="flex gap-2">
              <span className="px-2 py-1 text-xs bg-blue-50 border border-blue-200 text-blue-800 rounded">In Progress</span>
              <span className="px-2 py-1 text-xs bg-red-50 border border-red-200 text-red-800 rounded">High Priority</span>
            </div>
            <div className="mt-4 pt-3 border-t border-gray-100 flex gap-2">
              <button className="text-sm bg-blue-600 hover:bg-blue-700 text-white px-4 py-1.5 rounded transition-colors font-medium">Assign to me</button>
              <button className="text-sm bg-gray-100 hover:bg-gray-200 text-gray-700 px-4 py-1.5 rounded transition-colors font-medium">Edit details</button>
            </div>
          </div>
        );
      } else if (cmdLower.includes('error') || cmdLower.includes('fail')) {
        uiComponent = (
          <div className="p-4 border border-red-200 rounded-md bg-red-50 text-red-800 flex items-start gap-3">
            <svg className="w-5 h-5 mt-0.5 text-red-500 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>
            <div>
              <h4 className="font-bold">Failed to process intent</h4>
              <p className="text-sm mt-1 opacity-90">We couldn't determine the correct workflow. Try rephrasing as "Create a ticket for..."</p>
              <button className="mt-2 text-xs font-medium underline hover:text-red-900" onClick={() => setInput("Create a ticket for ")}>Try a suggestion</button>
            </div>
          </div>
        );
      } else {
        uiComponent = (
          <div className="p-3 border rounded bg-gray-50 text-gray-700 text-sm flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-green-500 inline-block"></span>
            Workflow scaffolded for: <span className="font-mono bg-white px-1 rounded border">{command}</span>
          </div>
        );
      }
      
      setMessages(prev => [...prev, { role: 'ai', isUI: true, content: uiComponent }]);
      setIsGenerating(false);
    }, 1500);
  };

  return (
    <div className="max-w-2xl mx-auto border border-gray-200 rounded-xl shadow-lg overflow-hidden flex flex-col h-[500px] bg-gray-50">
      <div className="bg-white p-4 border-b flex items-center justify-between shadow-sm z-10">
        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded bg-blue-600 flex items-center justify-center text-white font-bold text-xs">JF</div>
          <span className="font-semibold text-gray-800">IssueFlow Sandbox</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
          <span className="text-xs font-medium text-gray-500">System Ready</span>
        </div>
      </div>
      
      <div className="flex-1 p-5 overflow-y-auto space-y-6 bg-slate-50/50">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-gray-400 space-y-3">
            <svg className="w-12 h-12 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1" d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
            <p>Try saying "Create a critical issue for the auth bug"</p>
          </div>
        ) : (
          messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`${m.role === 'user' ? 'bg-blue-600 text-white px-4 py-2.5 rounded-2xl rounded-tr-sm shadow-sm max-w-[80%] text-sm' : 'w-full max-w-[90%]'}`}>
                {m.isUI ? m.content : m.content}
              </div>
            </div>
          ))
        )}
        {isGenerating && (
          <div className="flex justify-start">
            <div className="bg-white border shadow-sm rounded-2xl rounded-tl-sm px-4 py-3 flex items-center gap-2">
              <span className="flex gap-1">
                <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce"></span>
                <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce" style={{animationDelay: '0.15s'}}></span>
                <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce" style={{animationDelay: '0.3s'}}></span>
              </span>
              <span className="text-xs font-medium text-gray-500 ml-1">Analyzing intent & building UI...</span>
            </div>
          </div>
        )}
      </div>
      
      <div className="p-4 border-t bg-white">
        {error && <div className="text-xs text-red-500 mb-2 font-medium flex items-center gap-1"><svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>{error}</div>}
        <form onSubmit={(e) => { e.preventDefault(); simulateGenUI(input); setInput(''); }} className="flex gap-3">
          <input 
            type="text" 
            value={input}
            onChange={(e) => { setInput(e.target.value); setError(null); }}
            placeholder="Describe what you want to build..." 
            className={`flex-1 border ${error ? 'border-red-300 ring-1 ring-red-100' : 'border-gray-300'} rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-shadow shadow-sm`}
            disabled={isGenerating}
          />
          <button 
            type="submit" 
            disabled={isGenerating || !input.trim()}
            className="bg-black disabled:bg-gray-400 disabled:cursor-not-allowed hover:bg-gray-800 text-white px-5 py-2.5 rounded-lg text-sm font-medium transition-colors shadow-sm"
          >
            Generate
          </button>
        </form>
      </div>
    </div>
  );
}
