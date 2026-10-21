import sys
sys.path.insert(0, "/app/backend")
from config import settings
import sqlite3
from core.graph_rag import _tokens, search

c = sqlite3.connect(settings.rag_db_path)
c.row_factory = sqlite3.Row
print("chunk rows:", c.execute("SELECT count(*) c FROM chunks").fetchone()["c"])
for r in c.execute("SELECT id, source, substr(text,1,60) t FROM chunks LIMIT 3"):
    print("  ", r["id"], r["source"], repr(r["t"]))
q = "how do we renew a vehicle"
print("query tokens:", _tokens(q))
print("graph_chunks rows:", c.execute("SELECT count(*) c FROM graph_chunks").fetchone()["c"])
res = search("sales_1", q, top_k=4)
print("search results:", len(res))
for r in res[:2]:
    print("   score", r["score"], "entities", r["entities"][:5])
