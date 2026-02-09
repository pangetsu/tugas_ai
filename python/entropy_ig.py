import math
from collections import Counter, defaultdict

def entropy(data):
    labels = [row["target"] for row in data]
    total = len(labels)
    counts = Counter(labels)
    ent = 0
    for c in counts.values():
        p = c / total
        ent -= p * math.log2(p)
    return ent

def information_gain(data, attr):
    base = entropy(data)
    total = len(data)
    subsets = defaultdict(list)
    for row in data:
        subsets[row[attr]].append(row)
    weighted = sum((len(v)/total)*entropy(v) for v in subsets.values())
    return base - weighted
