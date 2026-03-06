import React, { useState } from 'react';

// Prototype: GenUI Component for JiraFlow
// Incorporates AI-driven conversational refinement and dynamic UI rendering
export const GenUIChatWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [prompt, setPrompt] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);

  const handleRefine = () => {
    setIsGenerating(true);
    // Simulate AI GenUI streaming response
    setTimeout(() => setIsGenerating(false), 1500);
  };

  return (
    <div className="gen-ui-wrapper border border-purple-500 rounded-lg p-4 relative bg-gray-50">
      <div className="absolute top-2 right-2 flex gap-2">
        <span className="text-xs bg-purple-100 text-purple-700 px-2 py-1 rounded">✨ GenUI Active</span>
      </div>
      
      {/* Dynamic Content Area */}
      <div className={`transition-opacity duration-300 ${isGenerating ? 'opacity-50' : 'opacity-100'}`}>
        {children}
      </div>

      {/* Conversational Refinement Bar */}
      <div className="mt-4 flex gap-2">
        <input 
          type="text" 
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Refine this UI (e.g., 'make the chart dark mode')"
          className="flex-1 px-3 py-2 text-sm border rounded shadow-sm focus:outline-purple-500"
        />
        <button 
          onClick={handleRefine}
          className="bg-purple-600 text-white px-4 py-2 rounded text-sm font-medium hover:bg-purple-700 disabled:bg-purple-300"
          disabled={isGenerating || !prompt}
        >
          {isGenerating ? 'Refining...' : 'Refine UI'}
        </button>
      </div>
    </div>
  );
};
