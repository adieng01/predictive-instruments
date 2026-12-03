"""Refresh index.html after editing browser.tsv (run it before you commit).

  python3 refresh_site.py

1. Checks that every image named in browser.tsv is in the images folder,
   spelled exactly the same, capitals included: GitHub Pages treats
   "Kalshi.png" and "kalshi.png" as different files, even though a Mac doesn't.
2. Saves a copy of browser.tsv inside index.html. The site reads browser.tsv
   directly when it's served from a web address (like GitHub Pages), but a page
   opened straight from disk isn't allowed to read other files, so it uses
   this copy instead.
3. Recomputes the description clusters (needs scikit-learn; skipped if it
   isn't installed).
"""
import csv, re, subprocess, sys, unicodedata
from pathlib import Path

here = Path(__file__).resolve().parent
tsv, page = here / "browser.tsv", here / "index.html"

text = tsv.read_text(encoding="utf-8")

# 1. Image names vs. the files in the images folder.
files = {unicodedata.normalize("NFC", f.name): f.name for f in (here / "images").glob("*") if f.is_file()}
by_lower = {k.lower(): v for k, v in files.items()}
problems = []
for row in csv.DictReader(text.splitlines(), delimiter="\t"):
    name = (row.get("image") or "").strip().strip("'\"").replace("\\", "/").split("/")[-1]
    if not name or name.lower().startswith("http"):
        continue
    key = unicodedata.normalize("NFC", name)
    if key in files:
        continue
    swap = re.sub(r"\.jpe?g$", lambda m: ".jpeg" if m.group(0).lower() == ".jpg" else ".jpg", key, flags=re.I)
    if swap in files:
        continue   # the site tries .jpg/.jpeg both ways
    near = by_lower.get(key.lower()) or by_lower.get(swap.lower())
    item = row.get("item", "?")
    problems.append(f"  {item}: \"{name}\" " + (f"-> the file is \"{near}\" (capitals must match online)" if near
                                                  else "isn't in the images folder"))
if problems:
    print("Images to fix (these will show a placeholder online):")
    print("\n".join(problems))
else:
    print("Images: every name in browser.tsv matches a file in the images folder.")

if "</script" in text.lower() or "<!--" in text:
    sys.exit("browser.tsv contains '</script' or '<!--', which can't be saved inside index.html.")
html = page.read_text(encoding="utf-8")
html, n = re.subn(r'(<script type="text/tab-separated-values" id="collection-data">)(.*?)(</script>)',
                  lambda m: m.group(1) + "\n" + text.strip("\n") + "\n" + m.group(3), html, flags=re.S)
if n != 1:
    sys.exit("Couldn't find the collection-data block in index.html.")
page.write_text(html, encoding="utf-8")
rows = len([l for l in text.splitlines()[1:] if l.strip()])
print(f"Saved {rows} rows from browser.tsv into index.html.")

try:
    import sklearn  # noqa: F401
except ImportError:
    print("scikit-learn isn't installed, so the description clusters weren't recomputed "
          "(pip install scikit-learn, then run this again).")
else:
    subprocess.run([sys.executable, str(here / "cluster_descriptions.py"), str(tsv), str(page)], check=True)
