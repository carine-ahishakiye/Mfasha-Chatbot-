import json, numpy as np, pandas as pd
from sentence_transformers import SentenceTransformer

MODEL = "carine01/kinya-e5-large"

def read_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def pick(row, names):
    for n in names:
        if n in row:
            return n
    raise SystemExit(f"None of {names} found. Keys are: {list(row)}")

queries  = read_jsonl("data/clean/splits/queries.jsonl")
passages = read_jsonl("data/processed/passages.jsonl")
qid_k  = pick(queries[0],  ["qid", "id", "query_id"])
qtx_k  = pick(queries[0],  ["text", "query", "question"])
pid_k  = pick(passages[0], ["pid", "id", "passage_id"])
ptx_k  = pick(passages[0], ["text", "passage", "contents", "body"])

qtext = {q[qid_k]: q[qtx_k] for q in queries}
test  = pd.read_csv("data/clean/splits/test_unseen.csv")
pids  = np.array([p[pid_k] for p in passages])
print(len(passages), "passages in the pool")

model = SentenceTransformer(MODEL)
P = model.encode(["passage: " + p[ptx_k] for p in passages],
                 normalize_embeddings=True, batch_size=16, show_progress_bar=True)
Q = model.encode(["query: " + qtext[q] for q in test.qid],
                 normalize_embeddings=True, batch_size=16)

top = pids[(Q @ P.T).argmax(axis=1)]
test["hit"] = (top == test.pos_pid.to_numpy()).astype(int)
print("questions:", len(test), "| passages:", test.pos_pid.nunique(),
      "| Recall@1:", round(test.hit.mean(), 3))
test.to_csv("results/unseen_per_question.csv", index=False)

groups = [g.hit.to_numpy() for _, g in test.groupby("pos_pid")]
rng = np.random.default_rng(42)
vals = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean()
        for _ in range(10000)]
print("95% interval:", np.percentile(vals, [2.5, 97.5]).round(3))