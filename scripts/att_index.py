"""把 All The Tropes 整站备份（wikiteam，2024-02-03，CC BY-SA 4.0）解析成本地 SQLite 索引。

用法：python att_index.py <allthetropesorg.tar.gz> <输出 att.db>
备份来源：https://huggingface.co/datasets/UBC-SLIME/allthetropes （不入仓库）
"""
import re, sqlite3, sys, tarfile
import xml.etree.ElementTree as ET

src, out = sys.argv[1], sys.argv[2]
con = sqlite3.connect(out)
con.executescript("""DROP TABLE IF EXISTS pages;
CREATE TABLE pages(title TEXT PRIMARY KEY, norm TEXT, redirect TEXT, text TEXT);""")
norm = lambda s: re.sub(r"[^0-9a-z]", "", s.lower())
RED = re.compile(r"^\s*#redirect\s*\[\[([^\]|#]+)", re.I)

with tarfile.open(src, "r:gz") as tf:
    m = next(x for x in tf if x.name.endswith("-current.xml"))
    f = tf.extractfile(m)
    n = 0
    title = ns = text = None
    for ev, el in ET.iterparse(f, events=("end",)):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "title":
            title = el.text
        elif tag == "ns":
            ns = el.text
        elif tag == "text":
            text = el.text or ""
        elif tag == "page":
            if ns == "0" and title:
                r = RED.match(text or "")
                con.execute("INSERT OR REPLACE INTO pages VALUES(?,?,?,?)",
                            (title, norm(title), r.group(1).strip() if r else None, None if r else text))
                n += 1
                if n % 20000 == 0:
                    con.commit(); print(n, flush=True)
            el.clear()
            title = ns = text = None
con.execute("CREATE INDEX ix_norm ON pages(norm)")
con.commit()
print("pages", n, "redirects", con.execute("SELECT COUNT(*) FROM pages WHERE redirect IS NOT NULL").fetchone()[0])
