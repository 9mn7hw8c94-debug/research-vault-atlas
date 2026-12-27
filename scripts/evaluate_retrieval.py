"""Evaluate retrieval on a small synthetic, labeled corpus."""
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from research_vault import core

CORPUS=[
 ("Character silhouettes","Use distinct silhouettes to improve character readability.",["design"]),
 ("Software regression tests","Run regression tests after changing code.",["software"]),
 ("Bread fermentation","Track fermentation temperature for consistent bread.",["cooking"]),
 ("Audio mixing levels","Balance audio levels and check for clipping.",["music"]),
 ("Garment seam testing","Test garment seams and fabric strength.",["clothing"]),
 ("Game navigation","Test game navigation with representative players.",["gaming"]),
]
QUERIES=[
 ("character silhouette readability",0),
 ("software regression tests",1),
 ("bread fermentation temperature",2),
 ("audio mixing clipping",3),
 ("garment seam fabric",4),
 ("game navigation players",5),
]
def main():
    with tempfile.TemporaryDirectory() as tmp:
        db=Path(tmp)/"evaluation.sqlite3"
        ids=[]
        for title,body,tags in CORPUS:
            r=core.add(title,body,tags=tags,path=db)
            core.review(r["id"],1,"approved",path=db)
            ids.append(r["id"])
        hits=0
        for query,index in QUERIES:
            results=core.task_context(query,limit=3,path=db)
            hits+=bool(results and results[0]["id"]==ids[index])
        print(f"Synthetic top-1 accuracy: {hits}/{len(QUERIES)}")
        return 0 if hits==len(QUERIES) else 1
if __name__=="__main__":
    raise SystemExit(main())
