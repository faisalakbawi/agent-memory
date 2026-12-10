# agent-memory

A small, inspectable long-term memory for LLM agents: rule-based write
policy, supersede semantics, hybrid retrieval (keyword + recency +
salience), consolidation, and a scripted multi-session scenario with
ablations. Stdlib only (sqlite3), fully deterministic.

## What it does

- **Write policy** (`extract.py`): rule-based extraction from user turns
  ("I live in Milan", "I'm allergic to peanuts", "Remember that ...").
  Each memory is a natural-language text plus a normalized key
  (`user.city`, `user.email`, ...). Corrections ("actually, ...") and
  single-valued keys **supersede** the older memory (archived, not
  deleted); multi-valued keys (preferences) coexist. An explicit
  "remember that X" boosts the fact's salience instead of writing a
  duplicate.
- **Retrieval** (`store.py`): score = w_kw * content-token overlap
  (stopword-filtered, 's'-normalized) + w_rec * exp(-age/decay-days) +
  w_sal * salience. Archived memories are invisible to queries.
- **Consolidation** (`consolidate.py`): merges same-key stragglers
  (single-valued keys only) and near-duplicate free-text memories
  (token Jaccard >= 0.8).

## Scenario eval

`eval/scenario.py`: a self-authored 3-session conversation (sessions 10
days apart) with planted facts, distractor chatter, and one correction
("I live in Milan" -> "Actually, I moved to Turin"). Six probes ask
natural questions; a probe passes if the expected value is in the top-1
retrieved memory. Timestamps are fixed - the whole eval is deterministic.

| variant | probes passed | reading |
|---|---|---|
| full hybrid | 6/6 | |
| no consolidation | 6/6 | consolidation adds nothing measurable here |
| keyword only | 6/6 | keyword overlap carries the load on this scenario |
| recency only | 1/6 | recency alone cannot retrieve |

**Honest reading.** The ablation's real finding is negative: recency-only
retrieval fails 5 of 6 probes, and this scenario does not show any gain
from adding recency and salience to keyword overlap. Consolidation shows no measurable benefit on this
scenario - supersede-on-write already resolves the one conflict, and no
probe targets a near-duplicate. 6 self-authored probes prove the plumbing
works, not that the design generalizes; a real eval wants an order of
magnitude more probes with independently written expectations.

## Run it

```
pip install -r requirements.txt   # pytest only
pytest -q
python eval/scenario.py           # writes results/scenario_eval.json
python eval/check_gates.py        # CI gate: full variant must pass 6/6
```

## Limitations

- Rule-based extraction is English, first-person, and covers eight
  patterns; it demonstrates the write policy, not NLP.
- Keyword retrieval has no embeddings: paraphrases that share no content
  tokens ("Where does he reside?") will miss. Stated plainly: this is a
  transparent baseline for comparison with future retrieval methods.
- Salience values are hand-assigned per rule. SQLite stores text in
  plaintext, including superseded records. Use synthetic data for this demo.
- The scenario, its facts, and its probes are self-authored.

Built with AI assistance.
