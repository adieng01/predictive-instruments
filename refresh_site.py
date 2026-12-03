"""Refresh index.html after editing browser.tsv (run it before you commit).

  python3 refresh_site.py

1. Checks that every image named in browser.tsv is in the images folder,
   spelled exactly the same, capitals included: GitHub Pages treats
   "Kalshi.png" and "kalshi.png" as different files, even though a Mac doesn't.
2. Saves a copy of browser.tsv inside index.html. The site reads browser.tsv
   directly when it's served from a web address (like GitHub Pages), but a page
   opened straight from disk isn't allowed to read other files, so it uses
   this copy instead.
3. Builds the search index: every description, split into passages of up to
   200 words, embedded with all-mpnet-base-v2 (as in the HW5 RAG notebook).
   The site then only has to embed the question, so searching is quick.
   Needs sentence-transformers:  pip install sentence-transformers
4. Recomputes the description clusters (needs scikit-learn).

Steps 3 and 4 are skipped, with a note, if their package isn't installed.
"""
import base64, json, re, subprocess, sys, unicodedata
from pathlib import Path

here = Path(__file__).resolve().parent
tsv, page = here / "browser.tsv", here / "index.html"

SEARCH_MODEL = "sentence-transformers/all-mpnet-base-v2"
PASSAGE_WORDS = 200


def read_rows(text):
    """Rows of the TSV, read exactly the way the site reads them."""
    lines = [l for l in re.split(r"\r?\n", text.lstrip("﻿")) if l.strip()]
    headers = [h.strip() for h in lines[0].split("\t")]
    rows = []
    for line in lines[1:]:
        cells = line.split("\t")
        rows.append({h: (cells[i] if i < len(cells) else "").strip() for i, h in enumerate(headers)})
    return headers, rows


def fnv(text):
    """FNV-1a over UTF-16 code units: the same fingerprint the site computes."""
    h = 0x811C9DC5
    data = text.encode("utf-16-le")
    for i in range(0, len(data), 2):
        h ^= data[i] | (data[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return format(h, "x")


def passages(headers, rows):
    """Each description as passages of at most 200 words (as on the site)."""
    out = []
    for row in rows:
        words = (row.get("description") or row.get(headers[0]) or "Untitled").split()
        parts = max(1, -(-len(words) // PASSAGE_WORDS))
        for p in range(parts):
            out.append((row.get(headers[0]) or "Untitled", p + 1, parts,
                        " ".join(words[p * PASSAGE_WORDS:(p + 1) * PASSAGE_WORDS])))
    return out


def put_block(html, block_id, content, kind="application/json"):
    pattern = rf'(<script type="{re.escape(kind)}" id="{block_id}">)(.*?)(</script>)'
    html, n = re.subn(pattern, lambda m: m.group(1) + content + m.group(3), html, flags=re.S)
    if n != 1:
        sys.exit(f"Couldn't find the {block_id} block in index.html.")
    return html


text = tsv.read_text(encoding="utf-8")
if "</script" in text.lower() or "<!--" in text:
    sys.exit("browser.tsv contains '</script' or '<!--', which can't be saved inside index.html.")
headers, rows = read_rows(text)

# 1. Image names vs. the files in the images folder.
files = {unicodedata.normalize("NFC", f.name): f.name for f in (here / "images").glob("*") if f.is_file()}
by_lower = {k.lower(): v for k, v in files.items()}
problems = []
for row in rows:
    name = (row.get("image") or "").strip().strip("'\"").replace("\\", "/").split("/")[-1]
    if not name or name.lower().startswith("http"):
        continue
    key = unicodedata.normalize("NFC", name)
    swap = re.sub(r"\.jpe?g$", lambda m: ".jpeg" if m.group(0).lower() == ".jpg" else ".jpg", key, flags=re.I)
    if key in files or swap in files:
        continue   # the site tries .jpg/.jpeg both ways
    near = by_lower.get(key.lower()) or by_lower.get(swap.lower())
    problems.append(f'  {row.get(headers[0], "?")}: "{name}" ' +
                    (f'-> the file is "{near}" (capitals must match online)' if near
                     else "isn't in the images folder"))
if problems:
    print("Images to fix (these will show a placeholder online):")
    print("\n".join(problems))
else:
    print("Images: every name in browser.tsv matches a file in the images folder.")

html = page.read_text(encoding="utf-8")

# 2. The saved copy of browser.tsv.
html = put_block(html, "collection-data", "\n" + text.strip("\r\n") + "\n", kind="text/tab-separated-values")
print(f"Saved {len(rows)} rows from browser.tsv into index.html.")

# 3. The search index.
try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    print("Search index: skipped, because sentence-transformers isn't installed "
          "(pip install sentence-transformers, then run this again).")
else:
    import numpy as np
    ps = passages(headers, rows)
    print(f"Search index: embedding {len(ps)} passages with {SEARCH_MODEL} …")
    model = SentenceTransformer(SEARCH_MODEL)
    vecs = model.encode([p[3] for p in ps], batch_size=16, show_progress_bar=True, convert_to_numpy=True)
    vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
    index = {
        "model": SEARCH_MODEL,
        "dim": int(vecs.shape[1]),
        "passage_words": PASSAGE_WORDS,
        "passages": [[item, part, parts, fnv(t)] for item, part, parts, t in ps],
        "vectors": base64.b64encode(vecs.astype("<f2").tobytes()).decode("ascii"),
    }
    html = put_block(html, "search-index", json.dumps(index, ensure_ascii=False))
    print(f"Search index: saved {len(ps)} passages into index.html.")

page.write_text(html, encoding="utf-8")

# 4. The description clusters.
try:
    import sklearn  # noqa: F401
except ImportError:
    print("Clusters: skipped, because scikit-learn isn't installed "
          "(pip install scikit-learn, then run this again).")
else:
    subprocess.run([sys.executable, str(here / "cluster_descriptions.py"), str(tsv), str(page)], check=True)
