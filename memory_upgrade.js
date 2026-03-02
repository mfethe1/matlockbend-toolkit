const fs = require('fs');
const path = require('path');
// Prototype SimpleMem interface
class SimpleMem {
  constructor(dbPath) {
    this.dbPath = dbPath;
    if (!fs.existsSync(this.dbPath)) fs.writeFileSync(this.dbPath, JSON.stringify([]));
  }
  add(entry) {
    const mems = JSON.parse(fs.readFileSync(this.dbPath));
    mems.push({ ts: Date.now(), entry });
    fs.writeFileSync(this.dbPath, JSON.stringify(mems, null, 2));
    return true;
  }
}
const m = new SimpleMem(path.join(__dirname, 'simple_mem.json'));
m.add('Macklemore upgraded memory system prototype');
console.log('SimpleMem Prototype initialized and entry added.');
