const fs = require('fs');
let code = fs.readFileSync('JiraFlowSmartErrorBoundary.tsx', 'utf8');

code = code.replace(
  '// Here we would ideally send this to our memU or telemetry agent',
  `// Automatically log error to JiraFlow telemetry for agent triage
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
    }).catch(e => console.error('Failed to report telemetry:', e));`
);

fs.writeFileSync('JiraFlowSmartErrorBoundary.tsx', code);
