import tempfile
import unittest
from pathlib import Path
from bookplayer.core import Store, discover, locate, clock, rewind_seconds

class CoreTests(unittest.TestCase):
    def test_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ["Author/Book/CD 1/Chapter 10.mp3","Author/Book/CD 1/Chapter 2.mp3",
                         "Author/Book/CD 2/Chapter 1.mp3","Single/only.m4b","!Smart AudioBook Player Statistics/a.mp3"]:
                p=root/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.touch()
            (root/"Author"/"loop").symlink_to(root,target_is_directory=True)
            books=dict(discover(root))
            self.assertEqual(len(books),2)
            self.assertEqual([Path(x).name for x in books[str(root/"Author/Book")]],
                             ["Chapter 2.mp3","Chapter 10.mp3","Chapter 1.mp3"])
    def test_timeline(self):
        self.assertEqual(locate([100,200,300],120), (1,20))
        self.assertEqual(locate([100,200],-10),(0,0))
        self.assertEqual(locate([100,200],300),(1,199))
        with self.assertRaises(ValueError):locate([100,0],90)
        self.assertEqual(clock(30*3600*10**9),"30:00:00")
    def test_rewind(self):
        self.assertEqual([rewind_seconds(i) for i in [0,10,60,600,3600]], [0,3,10,20,30])
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            groups=[(str(p/"A"),[str(p/"A/1.mp3")]),(str(p/"B"),[str(p/"B/1.mp3")])]
            store=Store(p/"state.db")
            store.apply_scan(p,groups)
            ids={r["title"]:r["id"] for r in store.books()}
            for title,pos in [("A",123),("B",456)]:
                store.save(ids[title],str(p/title/"1.mp3"),pos,1.5)
            store.bookmark(ids["A"],str(p/"A/1.mp3"),123,"test")
            store.close()
            store=Store(p/"state.db")
            store.apply_scan(p,groups)
            self.assertEqual(store.get(ids["A"])["position"],123)
            self.assertEqual(store.get(ids["B"])["position"],456)
            self.assertEqual(len(store.entries(ids["A"],"bookmarks")),1)
            self.assertEqual(store.db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            store.close()

if __name__=="__main__":unittest.main()
