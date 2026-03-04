import React, { useState, useEffect } from 'react';
import { GenUIChatWrapper } from './GenUI_Prototype';

// Phase 2: Winnie Self-Improvement
// GenUI component for Sanger/Fermware crossover points.
// Renders physical telemetry and generative flow data from the memU shared memory layer.

export const GenUITelemetryPanel: React.FC = () => {
  const [telemetry, setTelemetry] = useState<{ bioreactorTemp: number, generativeHits: number } | null>(null);

  useEffect(() => {
    // Simulate fetching from memU shared layer
    setTelemetry({
      bioreactorTemp: 37.2,
      generativeHits: 14
    });
  }, []);

  if (!telemetry) return <div className="p-4 text-gray-500 animate-pulse">Loading memU Telemetry...</div>;

  return (
    <GenUIChatWrapper>
      <div className="telemetry-dashboard grid grid-cols-2 gap-4 p-4 bg-white rounded-lg shadow-sm border border-gray-200">
        <div className="stat-card border-l-4 border-blue-500 pl-4 py-2">
          <h3 className="text-xs text-gray-500 uppercase tracking-wide font-semibold">Fermware Physical</h3>
          <p className="text-2xl font-bold text-gray-900">{telemetry.bioreactorTemp}°C</p>
          <span className="text-xs text-green-600 font-medium">Optimal Range</span>
        </div>
        <div className="stat-card border-l-4 border-purple-500 pl-4 py-2">
          <h3 className="text-xs text-gray-500 uppercase tracking-wide font-semibold">Sanger Generative</h3>
          <p className="text-2xl font-bold text-gray-900">{telemetry.generativeHits} Hits</p>
          <span className="text-xs text-purple-600 font-medium">PROTAC Identified</span>
        </div>
      </div>
    </GenUIChatWrapper>
  );
};
