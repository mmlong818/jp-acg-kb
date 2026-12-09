"""采集脚本公用：带重试的 HTTP、原始数据缓存目录。只用标准库。"""
import gzip, json, os, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
UA = "anime-trend-research-script/1.0"


def http(url, data=None, headers=None, retries=6, timeout=60):
    h = {"User-Agent": UA, "Accept-Encoding": "gzip"}
    if headers:
        h.update(headers)
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode("utf-8")
        h.setdefault("Content-Type", "application/json")
    for i in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
                    body = gzip.decompress(body)
                return body, dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, {}
            wait = int(e.headers.get("Retry-After", 0) or 0) or min(60, 5 * (i + 1))
            print(f"  HTTP {e.code}, wait {wait}s: {url[:90]}", flush=True)
            time.sleep(wait)
        except Exception as e:  # 网络抖动
            print(f"  {type(e).__name__}: {e}; retry", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"failed after {retries} tries: {url}")


def save(name, obj):
    os.makedirs(RAW, exist_ok=True)
    p = os.path.join(RAW, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return p


def load(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return json.load(f)
