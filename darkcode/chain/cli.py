"""chain.py - antarmuka baris perintah untuk katalog, path, dan gerbang bukti."""
from __future__ import annotations

import json
import sys

from darkcode.chain.catalog import KATALOG, KATEGORI
from darkcode.chain.gate import Bukti, rantai_penuh
from darkcode.chain.plan import longest_chain, path_ke, susun


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "list"
    if cmd == "list":
        for k, nama in KATEGORI.items():
            ts = [t.nama for t in KATALOG if t.kategori == k]
            print(f"{nama} ({len(ts)}): {', '.join(ts)}")
    elif cmd == "path":
        punya = set(argv[1].split(",")) if len(argv) > 1 else set()
        putih = "--whitebox" in argv
        for s in susun(punya, putih):
            print(f"{s.skor:5.2f}  {s.tek.nama:<22} [{s.tek.kategori}]  {s.alasan}")
    elif cmd == "to":
        target, punya = argv[1], set(argv[2].split(",")) if len(argv) > 2 else set()
        for i, s in enumerate(path_ke(target, punya), 1):
            print(f"{i}. {s.tek.nama:<22} dampak={s.tek.dampak}  -> {', '.join(s.tek.hasil)}")
    elif cmd == "longest":
        punya = set(argv[1].split(",")) if len(argv) > 1 else set()
        for i, s in enumerate(longest_chain(punya), 1):
            print(f"{i}. {s.tek.nama:<22} dampak={s.tek.dampak}")
    elif cmd == "gate":
        b = [Bukti(x.split(":")[0], x.split(":")[1], ulang=int(x.split(":")[2]) if x.count(":") > 1 else 1)
             for x in argv[1:]]
        print(json.dumps(rantai_penuh(b), indent=1, ensure_ascii=False))
    else:
        print("pakai: chain.py list | path art1,art2 [--whitebox] | to hasil art1,art2 | longest art1,art2 | gate tek:file[:ulang] ...")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
