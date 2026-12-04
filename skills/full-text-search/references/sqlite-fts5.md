# SQLite FTS5

FTS5 ships with SQLite in Python, Node (better-sqlite3), Android and iOS builds. It ranks with
BM25.

## External-content table that stays in sync with triggers

```sql
CREATE TABLE notes (
  id    INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body  TEXT NOT NULL DEFAULT ''
);

CREATE VIRTUAL TABLE notes_fts USING fts5(
  title, body,
  content='notes', content_rowid='id',
  tokenize='porter unicode61 remove_diacritics 2'
);

CREATE TRIGGER notes_ai AFTER INSERT ON notes BEGIN
  INSERT INTO notes_fts(rowid, title, body) VALUES (new.id, new.title, new.body);
END;
CREATE TRIGGER notes_ad AFTER DELETE ON notes BEGIN
  INSERT INTO notes_fts(notes_fts, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
END;
CREATE TRIGGER notes_au AFTER UPDATE ON notes BEGIN
  INSERT INTO notes_fts(notes_fts, rowid, title, body) VALUES ('delete', old.id, old.title, old.body);
  INSERT INTO notes_fts(rowid, title, body) VALUES (new.id, new.title, new.body);
END;

-- To rebuild from the content table (after a bulk load or a tokenizer change):
INSERT INTO notes_fts(notes_fts) VALUES ('rebuild');
```

## Query

```sql
SELECT n.id, n.title,
       bm25(notes_fts, 5.0, 1.0) AS score,           -- title weight 5, body weight 1
       snippet(notes_fts, 1, '<mark>', '</mark>', '…', 12) AS snippet
FROM notes_fts
JOIN notes n ON n.id = notes_fts.rowid
WHERE notes_fts MATCH ?
ORDER BY score                                       -- lower bm25() is better
LIMIT 20;
```

## Make user input safe

FTS5 `MATCH` has its own syntax. Characters such as `"`, `-`, `:`, `*`, `(`, and the words
`AND`, `OR`, `NOT` and `NEAR`, are operators. To match words literally, quote each term:

```python
import re
def fts5_query(user_input: str, prefix_last: bool = True) -> str:
    terms = re.findall(r"\w+", user_input, flags=re.UNICODE)
    if not terms:
        return ""
    quoted = ['"' + t.replace('"', '""') + '"' for t in terms]
    if prefix_last:
        quoted[-1] += "*"          # prefix match on the word being typed
    return " ".join(quoted)        # implicit AND
```

To make prefix queries fast, add `prefix='2 3'` to the table definition.

## Limits

FTS5 has no fuzzy matching (use the `spellfix1` extension or a trigram tokenizer:
`tokenize='trigram'`). It has no facets beyond SQL `GROUP BY`, and it is local to a single process.
