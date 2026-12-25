"""核对 MCP 服务器（mcp/server.py）的名称解析是否与浏览页（web/index.html）一致。
做法：用 node 直接执行浏览页里构建名称表（KBN）和生成链接（kbLink）的原始代码，得到每个名字在页面上链到哪一条；
再逐个对比 server.py 的 resolve（互链名字）和 find（用户给的 id 或名称）。
改了 index.html 的 KBN、kbLink，或 server.py 的 lookup、resolve、find 之后跑一遍。需要 node；有不一致时退出码为 1。
用法：python -X utf8 check_mcp_resolve.py
"""
import importlib.util, json, os, shutil, subprocess, sys
from common import ROOT

HTML = os.path.join(ROOT, "web", "index.html")
DATA = os.path.join(ROOT, "web", "data.js")
SERVER = os.path.join(ROOT, "mcp", "server.py")

# 在 node 里取出页面的两段原始代码执行，输出 {名字: 条目 id 或 null}
ORACLE_JS = r"""
const fs = require("fs");
const [htmlPath, dataPath] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, "utf8");
const kbn = html.match(/^const KB=D\.kb\|\|\[\], KBN=new Map\(\);.*$/m);
const link = html.match(/^function kbLink\(n\)\{.*\}$/m);
if (!kbn || !link) { console.error("NOT_FOUND"); process.exit(3); }
const window = {};
eval(fs.readFileSync(dataPath, "utf8"));
const { KB, kbLink } = new Function("D", "esc", kbn[0] + "\n" + link[0] + "\nreturn {KB, kbLink};")(window.DB, x => String(x));
const names = new Set();
for (const e of KB) {
  for (const f of ["parents", "related", "combos"]) for (const n of e[f]) names.add(n);
  for (const n of [e.zh, e.ja, ...e.alias]) if (n) names.add(n);
}
const out = {};
for (const n of names) { const m = kbLink(n).match(/data-kb="([^"]+)"/); out[n] = m ? m[1] : null; }
process.stdout.write(JSON.stringify(out));
"""


def page_links():
    if not shutil.which("node"):
        sys.exit("需要 node 来执行浏览页的代码，没有找到 node。")
    r = subprocess.run(["node", "-", HTML, DATA], input=ORACLE_JS.encode("utf-8"), capture_output=True)
    if r.returncode == 3:
        sys.exit("在 web/index.html 里找不到 KBN 或 kbLink 的那两行，页面改了写法，需要同步更新本脚本里的匹配规则。")
    if r.returncode:
        sys.exit("node 执行失败：" + r.stderr.decode("utf-8", "replace"))
    return json.loads(r.stdout.decode("utf-8"))


def load_server():
    os.environ["JP_ACG_KB_DATA"] = DATA
    spec = importlib.util.spec_from_file_location("jp_acg_kb_server", SERVER)
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    return srv


def main():
    want, srv = page_links(), load_server()
    gid = lambda e: e["id"] if e else None
    errs = []
    # 互链里的名字和各条目自己的名字：resolve 必须和页面链到同一条（页面不出链接的，resolve 也应为空）
    diff = [(n, w, gid(srv.resolve(n))) for n, w in want.items() if gid(srv.resolve(n)) != w]
    if diff:
        errs.append(f"resolve 与浏览页不同 {len(diff)} 个（名字, 页面, MCP），例：{diff[:10]}")
    # find：页面能链到的名字要找到同一条；id 和中文名要找到条目自己（含存档条目）；英文名能宽松匹配到
    diff = [(n, w, gid(srv.find(n))) for n, w in want.items() if w and gid(srv.find(n)) != w]
    if diff:
        errs.append(f"find 与浏览页不同 {len(diff)} 个（名字, 页面, MCP），例：{diff[:10]}")
    kb = srv.db()["kb"]
    bad = [e["id"] for e in kb if gid(srv.find(e["id"])) != e["id"]]
    if bad:
        errs.append(f"find(id) 找不到自己 {len(bad)} 条，例：{bad[:10]}")
    bad = [(e["id"], e["zh"], gid(srv.find(e["zh"]))) for e in kb if gid(srv.find(e["zh"])) != e["id"]]
    if bad:
        errs.append(f"find(中文名) 找不到自己 {len(bad)} 条，例：{bad[:10]}")
    bad = [(e["id"], e["en"]) for e in kb if e["en"] and srv.norm(e["en"]) and not srv.find(e["en"].upper())]
    if bad:
        errs.append(f"find(英文名，忽略大小写) 找不到 {len(bad)} 条，例：{bad[:10]}")
    print("\n".join(errs) if errs else f"OK：{len(want)} 个名字的 resolve 与浏览页相同，find 检查通过")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
