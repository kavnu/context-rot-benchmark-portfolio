"""fetch_docs.py - downloads the Node.js API docs (Markdown) into data/lab07_docs/ if you do NOT have lab 7's copy.
   python fetch_docs.py            (pinned to one Node version, so every teammate gets byte-identical files)
   If you still have lab 7's docs folder, copy those .md files into data/lab07_docs/ instead and skip this script.
   EVERYONE ON THE TEAM MUST USE THE SAME DOCS, or the corpus, the facts' positions and the results will differ."""
import os, re, sys, requests
from config import DATA_DIR

NODE_VERSION = "v22.11.0"
BASE = f"https://nodejs.org/dist/{NODE_VERSION}/docs/api/"
OUT = f"{DATA_DIR}/lab07_docs"


def main():
    os.makedirs(OUT, exist_ok=True)
    index = requests.get(BASE + "index.html", timeout=60).text
    names = sorted(set(re.findall(r'href="([a-z0-9_-]+)\.html" class="nav-', index)) - {"index", "all"})
    ok = 0
    for n in names:
        path = f"{OUT}/{n}.md"
        if os.path.exists(path):
            ok += 1
            continue
        r = requests.get(BASE + n + ".md", timeout=60)
        if r.status_code != 200 or not r.text.lstrip().startswith(("#", "<!--")):
            print("skip", n, r.status_code)
            continue
        open(path, "w", encoding="utf-8").write(r.text)
        ok += 1
    print(f"{ok} docs in {OUT}/ (Node.js {NODE_VERSION})")
    if ok < 40:
        sys.exit("too few docs downloaded - check your internet connection and run again")


if __name__ == "__main__":
    main()
