import React from 'react';

export const JiraFlowEmptyState = () => {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-center border-2 border-dashed border-gray-200 rounded-xl bg-gray-50/50">
      <div className="w-16 h-16 mb-4 rounded-full bg-blue-50 flex items-center justify-center">
        <svg className="w-8 h-8 text-blue-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
        </svg>
      </div>
      <h3 className="text-lg font-semibold text-gray-900 mb-2">No active flows yet</h3>
      <p className="text-sm text-gray-500 max-w-sm mb-6">
        Get started by creating your first AI-driven workflow. Connect your tools and let JiraFlow automate the busywork.
      </p>
      <button className="inline-flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors shadow-sm">
        <svg className="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
        </svg>
        Create New Flow
      </button>
    </div>
  );
};
