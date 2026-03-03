import sys
import math
from collections import Counter

def entropy(text):
    freq = Counter(text)
    probs = [count/len(text) for count in freq.values()]
    return -sum(p * math.log2(p) for p in probs)

def compress_memory(lines, threshold=3.5):
    """SimpleMem-style entropy pruning: drops low-information lines (like 'ok', 'yes', 'done')."""
    kept = []
    for line in lines:
        if not line.strip(): continue
        ent = entropy(line.strip())
        if ent > threshold:
            kept.append(line)
    return kept

if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r') as f:
            lines = f.readlines()
        compressed = compress_memory(lines)
        print(f"Original: {len(lines)} lines | Compressed: {len(compressed)} lines | Saved: {100 - (len(compressed)/len(lines)*100):.1f}%")
        with open(sys.argv[1] + ".compressed", 'w') as f:
            f.writelines(compressed)