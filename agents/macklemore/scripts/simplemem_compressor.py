import sys, re, math
from collections import Counter

def entropy(text):
    if not text: return 0
    freq = Counter(text)
    probs = [count/len(text) for count in freq.values()]
    return -sum(p * math.log2(p) for p in probs)

def compress_memory(lines, threshold=3.5):
    """SimpleMem-style lifelong memory compression: merges temporal logs, drops low-info lines."""
    kept = []
    # Identify repeated action sequences
    action_pattern = re.compile(r'^\[\d{2}:\d{2}:\d{2}\]\s+(.*)$')
    last_action = None
    count = 1

    for line in lines:
        stripped = line.strip()
        if not stripped: continue
        
        # Prune very low entropy or pure filler
        ent = entropy(stripped)
        if ent < threshold and len(stripped) < 20:
            continue
            
        m = action_pattern.match(stripped)
        if m:
            action = m.group(1)
            if action == last_action:
                count += 1
                continue
            else:
                if last_action:
                    kept.append(f"[Merged x{count}] {last_action}\n" if count > 1 else f"{last_action}\n")
                last_action = action
                count = 1
        else:
            if last_action:
                kept.append(f"[Merged x{count}] {last_action}\n" if count > 1 else f"{last_action}\n")
                last_action = None
                count = 1
            kept.append(line)

    if last_action:
        kept.append(f"[Merged x{count}] {last_action}\n" if count > 1 else f"{last_action}\n")

    return kept

if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r') as f:
            lines = f.readlines()
        compressed = compress_memory(lines)
        pct = 100 - (len(compressed)/max(1, len(lines))*100)
        print(f"Original: {len(lines)} lines | Compressed: {len(compressed)} lines | Saved: {pct:.1f}%")
        with open(sys.argv[1] + ".compressed", 'w') as f:
            f.writelines(compressed)
    else:
        print("Usage: python3 simplemem_compressor.py <file.md>")
