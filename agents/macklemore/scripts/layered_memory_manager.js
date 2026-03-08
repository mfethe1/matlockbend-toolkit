const fs = require('fs');
const path = require('path');

class LayeredMemoryManager {
    constructor() {
        this.baseDir = path.join(__dirname, '../memory_layers');
        this.layers = {
            working: path.join(this.baseDir, 'working.json'),
            episodic: path.join(this.baseDir, 'episodic.json'),
            semantic: path.join(this.baseDir, 'semantic.json'),
            governance: path.join(this.baseDir, 'governance.log')
        };
        this._init();
    }

    _init() {
        if (!fs.existsSync(this.baseDir)) fs.mkdirSync(this.baseDir, { recursive: true });
        for (const [layer, file] of Object.entries(this.layers)) {
            if (!fs.existsSync(file)) {
                if (layer === 'governance') {
                    fs.writeFileSync(file, '');
                } else {
                    fs.writeFileSync(file, JSON.stringify([]));
                }
            }
        }
    }

    addWorkingMemory(event) {
        let wm = JSON.parse(fs.readFileSync(this.layers.working, 'utf8'));
        wm.push({ ...event, timestamp: new Date().toISOString() });
        
        // Compaction: keep last 10
        if (wm.length > 10) {
            const evicted = wm.shift();
            this.archiveToEpisodic(evicted);
        }
        
        fs.writeFileSync(this.layers.working, JSON.stringify(wm, null, 2));
        this.logGovernance('ADD_WORKING', event.id || 'unknown');
    }

    archiveToEpisodic(event) {
        let em = JSON.parse(fs.readFileSync(this.layers.episodic, 'utf8'));
        em.push({ summary: `Archived event: ${event.content || 'N/A'}`, original: event });
        fs.writeFileSync(this.layers.episodic, JSON.stringify(em, null, 2));
    }

    addSemantic(fact) {
        let sm = JSON.parse(fs.readFileSync(this.layers.semantic, 'utf8'));
        sm.push({ fact, updated_at: new Date().toISOString() });
        fs.writeFileSync(this.layers.semantic, JSON.stringify(sm, null, 2));
        this.logGovernance('ADD_SEMANTIC', fact.substring(0, 20));
    }

    logGovernance(action, details) {
        const logEntry = `[${new Date().toISOString()}] ${action}: ${details}\n`;
        fs.appendFileSync(this.layers.governance, logEntry);
    }

    queryContext() {
        return {
            working: JSON.parse(fs.readFileSync(this.layers.working, 'utf8')),
            semantic: JSON.parse(fs.readFileSync(this.layers.semantic, 'utf8'))
        };
    }
}

// Demo
if (require.main === module) {
    const mem = new LayeredMemoryManager();
    mem.addWorkingMemory({ content: "User asked about memory systems." });
    mem.addSemantic("User is interested in 4-layer memory architecture.");
    for (let i = 0; i < 12; i++) {
        mem.addWorkingMemory({ content: `Event ${i}` });
    }
    console.log("Memory context retrieved successfully.");
    console.log(`Working items: ${mem.queryContext().working.length}`);
    console.log("Governance log appended.");
}

module.exports = LayeredMemoryManager;
