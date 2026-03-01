const fs = require('fs');
const path = require('path');

// Prototype: Letta-style memory tiering (Core vs Archival)
// Shifts older memory items from active context (today.md) to archival vector storage.

const MEMORY_DIR = path.join(__dirname, '../../../../memory');
const TODAY_FILE = path.join(MEMORY_DIR, 'today.md');
const ARCHIVE_FILE = path.join(MEMORY_DIR, 'archival.jsonl');

function runTiering() {
    if (!fs.existsSync(TODAY_FILE)) return console.log('No today.md found.');
    const content = fs.readFileSync(TODAY_FILE, 'utf-8');
    const lines = content.split('\n');
    
    // Simple heuristic: if today.md > 100 lines, archive the top 50 lines that aren't headers
    if (lines.length > 100) {
        const toArchive = lines.slice(0, 50).filter(l => l.trim() && !l.startsWith('#'));
        const remaining = lines.slice(50).join('\n');
        
        fs.writeFileSync(TODAY_FILE, remaining);
        
        const archiveLines = toArchive.map(line => JSON.stringify({
            timestamp: new Date().toISOString(),
            content: line,
            tier: 'archival'
        })).join('\n') + '\n';
        
        fs.appendFileSync(ARCHIVE_FILE, archiveLines);
        console.log(`Archived ${toArchive.length} lines from active memory to archival storage.`);
    } else {
        console.log('Active memory is within context limits. No tiering needed.');
    }
}

runTiering();
