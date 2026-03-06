const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const LOG_FILE = path.join(process.env.HOME, '.openclaw/logs/gateway.err.log');
const CONFIG_FILE = path.join(process.env.HOME, '.openclaw/openclaw.json');

const FAILOVER_PATTERN = /FailoverError: OAuth token refresh failed for (.*?):/g;

function checkAndFailover() {
    if (!fs.existsSync(LOG_FILE)) return;
    
    // Read last 100 lines of log
    const logs = execSync(`tail -n 100 "${LOG_FILE}"`).toString();
    const failingProviders = new Set();
    
    let match;
    while ((match = FAILOVER_PATTERN.exec(logs)) !== null) {
        failingProviders.add(match[1]);
    }
    
    if (failingProviders.size === 0) {
        console.log("No OAuth failures detected.");
        return;
    }

    console.log(`Detected failing OAuth providers: ${Array.from(failingProviders).join(', ')}`);
    
    // Fallback logic
    if (fs.existsSync(CONFIG_FILE)) {
        let configStr = fs.readFileSync(CONFIG_FILE, 'utf-8');
        let updated = false;
        
        for (const provider of failingProviders) {
            // Very naive replace for the sake of the prototype
            // Replace primary if it starts with the failing provider
            const regex = new RegExp(`"primary": "${provider}/(.*?)"`, 'g');
            if (regex.test(configStr)) {
                configStr = configStr.replace(regex, `"primary": "anthropic/claude-opus-4-6"`);
                updated = true;
                console.log(`Failing provider ${provider} primary usage replaced with anthropic/claude-opus-4-6.`);
            }
        }
        
        if (updated) {
            fs.writeFileSync(CONFIG_FILE, configStr, 'utf-8');
            console.log("Updated openclaw.json with failover model. Restarting gateway...");
            try {
                execSync('openclaw gateway restart', { stdio: 'inherit' });
            } catch (e) {
                console.log("Failed to restart gateway:", e.message);
            }
        }
    }
}

checkAndFailover();