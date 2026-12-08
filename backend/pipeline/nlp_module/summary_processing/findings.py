import re
from collections import defaultdict

FINDING_FIELDS = ["topics", "themes", "challenges", "experiences"]

# edit freely: variant -> canonical label (normalized form)
ALIASES = {
    "time management strategies": "time management",
    "managing time": "time management",
    "wellbeing": "well being",
    "personal well being": "well being",
}

def _norm(text):
    t = text.lower().replace("-", " ")
    t = re.sub(r"[^a-z0-9 ]", "", t)
    t = re.sub(r"^(the|a|an) ", "", t.strip())
    words = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
             for w in t.split()]
    t = " ".join(words)
    return ALIASES.get(t, t)

def _chunk(cid):
    head, sep, tail = str(cid).partition(":")
    return tail if sep else head

def build_findings(df, min_chunks=2):
    df = df.copy()
    df["chunk"] = df["chunk_id"].map(_chunk)
    df["key"] = df["statement"].map(_norm)
    links = df[df["field"] == "stated_links"]

    findings = []
    base = df[df["field"].isin(FINDING_FIELDS)]
    for key, g in base.groupby("key"):
        chunks = sorted(g["chunk"].unique())
        if len(chunks) < min_chunks:
            continue
        label = g["statement"].str.strip().value_counts().index[0]
        hits = links[links["statement"].map(_norm).str.contains(re.escape(key))]
        findings.append({
            "label": label,
            "fields": sorted(g["field"].unique()),
            "n_chunks": len(chunks),
            "chunks": chunks,
            "stated_links": [{"chunk": c, "statement": s}
                             for c, s in zip(hits["chunk"], hits["statement"])],
        })
    return sorted(findings, key=lambda f: (-f["n_chunks"], f["label"].lower()))