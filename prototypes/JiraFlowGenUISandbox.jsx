import React, { useState } from 'react';

export default function GenUIDemoSandbox() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [isGenerating, setIsGenerating] = useState(false);

  const simulateGenUI = (command) => {
    setIsGenerating(true);
    setMessages(prev => [...prev, { role: 'user', content: command }]);
    
    setTimeout(() => {
      let uiComponent;
      if (command.toLowerCase().includes('ticket')) {
        uiComponent = (
          <div className="p-4 border rounded-md bg-gray-50 dark:bg-gray-800">
            <h4 className="font-bold">Jira-001: Implement GenUI Sandbox</h4>
            <div className="flex gap-2 mt-2">
              <span className="px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded">In Progress</span>
              <span className="px-2 py-1 text-xs bg-red-100 text-red-800 rounded">High Priority</span>
            </div>
            <button className="mt-3 text-sm bg-blue-600 text-white px-3 py-1 rounded">Assign to me</button>
          </div>
        );
      } else {
        uiComponent = <div className="p-2 text-gray-600">Generated workflow scaffold for: {command}</div>;
      }
      
      setMessages(prev => [...prev, { role: 'ai', isUI: true, content: uiComponent }]);
      setIsGenerating(false);
    }, 1200);
  };

  return (
    <div className="max-w-2xl mx-auto border rounded-xl shadow-sm overflow-hidden flex flex-col h-[400px]">
      <div className="bg-gray-100 p-3 border-b font-medium text-sm flex items-center justify-between">
        <span>JiraFlow Sandbox</span>
        <span className="text-xs bg-green-200 text-green-800 px-2 py-1 rounded-full">Live Demo</span>
      </div>
      
      <div className="flex-1 p-4 overflow-y-auto space-y-4 bg-white">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`${m.role === 'user' ? 'bg-blue-600 text-white px-4 py-2 rounded-2xl max-w-[80%]' : 'w-full'}`}>
              {m.isUI ? m.content : m.content}
            </div>
          </div>
        ))}
        {isGenerating && (
          <div className="flex justify-start">
            <div className="animate-pulse bg-gray-200 rounded-2xl px-4 py-2">Generating interface...</div>
          </div>
        )}
      </div>
      
      <div className="p-3 border-t bg-white">
        <form onSubmit={(e) => { e.preventDefault(); input && simulateGenUI(input); setInput(''); }} className="flex gap-2">
          <input 
            type="text" 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="E.g., 'Create a high priority ticket'" 
            className="flex-1 border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button type="submit" className="bg-black text-white px-4 py-2 rounded-lg text-sm font-medium">Send</button>
        </form>
      </div>
    </div>
  );
}
