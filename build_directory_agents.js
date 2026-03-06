import fs from 'fs';
import path from 'path';

const basePath = '/Volumes/Edrive/Projects';
const outPatch = './agent-patch.json';

const getStack = (dir) => {
  let stack = [];
  try {
    const files = fs.readdirSync(dir);
    if (files.includes('package.json')) stack.push('Node/JS/TS');
    if (files.includes('next.config.js') || files.includes('next.config.mjs')) stack.push('Next.js');
    if (files.includes('requirements.txt') || files.includes('pyproject.toml') || files.includes('Pipfile')) stack.push('Python');
    if (files.includes('Cargo.toml')) stack.push('Rust');
    if (files.includes('go.mod')) stack.push('Go');
    if (files.includes('.git')) stack.push('Git');
    return stack.join(', ') || 'Unknown/General';
  } catch (e) {
    return 'Unknown';
  }
};

const main = () => {
  if (!fs.existsSync(basePath)) {
    console.error('Edrive not mounted.');
    process.exit(1);
  }

  const dirs = fs.readdirSync(basePath).filter(f => !f.startsWith('.') && fs.statSync(path.join(basePath, f)).isDirectory());
  
  const agentsList = [];

  for (const dir of dirs) {
    const fullPath = path.join(basePath, dir);
    const stack = getStack(fullPath);
    
    // Skip likely non-code projects if empty stack (optional, here we process all major ones)
    if (stack === 'Unknown' || stack === 'Unknown/General') continue;

    const agentId = `${dir.toLowerCase().replace(/[^a-z0-9]/g, '-')}-specialist`;
    
    // Create local .openclaw/AGENTS.md
    const openclawDir = path.join(fullPath, '.openclaw');
    if (!fs.existsSync(openclawDir)) fs.mkdirSync(openclawDir, { recursive: true });
    
    const agentMdPath = path.join(openclawDir, 'AGENTS.md');
    const content = `# Context-Aware Agent: ${dir}
You are the primary specialized agent for ${dir}.
Your tech stack is: ${stack}.

## Core Rules
1. Maintain strict 7-10 skill limitation.
2. Default to action.
3. Test all code before finalizing.
`;
    fs.writeFileSync(agentMdPath, content);
    
    // Add to openclaw config representation
    agentsList.push({
      id: agentId,
      name: `${dir} Specialist`,
      workspace: fullPath,
      model: {
        primary: 'openai-codex/gpt-5.3-codex',
        fallbacks: ['anthropic/claude-sonnet-4-6']
      },
      subagents: { allowAgents: [] },
      tools: {
        profile: 'coding',
        deny: ['gateway', 'cron', 'message', 'nodes', 'canvas', 'group:ui']
      }
    });
    
    console.log(`Generated agent for ${dir} (Stack: ${stack})`);
  }

  fs.writeFileSync(outPatch, JSON.stringify({ agents: { list: agentsList } }, null, 2));
  console.log(`\nCreated ${agentsList.length} local project agents. Config patch written to ${outPatch}`);
};

main();
