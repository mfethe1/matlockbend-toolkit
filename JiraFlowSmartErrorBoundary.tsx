import React, { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children?: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  errorMsg: string;
  copied: boolean;
}

export class JiraFlowSmartErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    errorMsg: '',
    copied: false
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, errorMsg: error.message, copied: false };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Uncaught error:', error, errorInfo);
    
    // Auto-recover from chunk load errors (often caused by new deployments)
    const isChunkLoadError = error.message.toLowerCase().includes('chunk') || 
                             error.message.toLowerCase().includes('dynamically imported module');
    
    if (isChunkLoadError) {
      const hasReloaded = sessionStorage.getItem('jiraflow_chunk_reload');
      if (!hasReloaded) {
        sessionStorage.setItem('jiraflow_chunk_reload', 'true');
        window.location.reload();
        return; // Skip telemetry on auto-recover
      }
    } else {
      sessionStorage.removeItem('jiraflow_chunk_reload');
    }

    // Automatically log error to JiraFlow telemetry for agent triage
    fetch('/api/v1/telemetry/error', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        error: error.message, 
        stack: error.stack,
        componentStack: errorInfo.componentStack,
        url: window.location.href,
        timestamp: new Date().toISOString()
      })
    }).catch(e => console.error('Failed to report telemetry:', e));
  }

  private handleReset = () => {
    this.setState({ hasError: false, errorMsg: '', copied: false });
  };

  private copyError = () => {
    navigator.clipboard.writeText(this.state.errorMsg);
    this.setState({ copied: true });
    setTimeout(() => this.setState({ copied: false }), 2000);
  };

  public render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-[400px] flex items-center justify-center p-8 bg-slate-950 text-slate-50 rounded-xl border border-red-500/20 shadow-lg shadow-red-500/10">
          <div className="max-w-md text-center">
            <div className="w-16 h-16 bg-red-500/10 rounded-full flex items-center justify-center mx-auto mb-6">
              <svg className="w-8 h-8 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <h2 className="text-xl font-bold text-white mb-2">Something went wrong</h2>
            <div className="relative mb-6">
              <p className="text-slate-400 text-sm bg-slate-900/50 p-3 pr-10 rounded-lg border border-white/5 font-mono text-left overflow-auto">
                {this.state.errorMsg}
              </p>
              <button 
                onClick={this.copyError}
                className="absolute top-2 right-2 p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded transition"
                title="Copy Error"
              >
                {this.state.copied ? '✓' : '📋'}
              </button>
            </div>
            <div className="flex gap-4 justify-center">
              <button 
                onClick={this.handleReset}
                className="px-6 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg transition text-sm font-medium"
              >
                Retry Connection
              </button>
              <button 
                onClick={() => window.location.reload()}
                className="px-6 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg transition text-sm font-medium"
              >
                Reload Page
              </button>
            </div>
            <div className="mt-4">
              <a href={`mailto:support@protelynx.ai?subject=JiraFlow Error Report&body=${encodeURIComponent(this.state.errorMsg)}`} className="text-sm text-purple-400 hover:text-purple-300 underline">
                Contact Support
              </a>
            </div>
            <p className="mt-6 text-xs text-slate-500">
              JiraFlow's AI agent has been notified and is analyzing this failure.
            </p>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
