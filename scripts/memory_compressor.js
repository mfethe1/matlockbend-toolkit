const fs = require('fs');

function compressMemory(rawText) {
  // Prototype SimpleMem/Mem0 style summarization + entity extraction
  // In a real implementation this calls an LLM with a strict token budget prompt.
  const entities = rawText.match(/\b[A-Z][a-z]+\b/g) || [];
  const uniqueEntities = [...new Set(entities)];
  const compressed = rawText.substring(0, 50) + "... [compressed]";
  
  return {
    entities: uniqueEntities,
    summary: compressed,
    timestamp: new Date().toISOString()
  };
}

const sample = "Michael discussed the new JiraFlow integration on Railway with Lenny. They decided to use pgvector.";
const result = compressMemory(sample);

fs.writeFileSync('compressed_mem.json', JSON.stringify(result, null, 2));
console.log("Memory successfully compressed and structured (SimpleMem/Mem0 pattern):", result);
