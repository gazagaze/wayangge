# Label manusia

Satu berkas JSON per target. `expected` = kelas yang BENAR-BENAR tembus (bukan tebakan).
Dipakai: `.venv/bin/python scripts/eval.py --dir evalset/human -n 50`.

    {"target": "https://contoh.tld", "tech": "php laravel",
     "expected": ["sqli", "xss"], "catatan": "sqli di ?id=, xss di ?q="}

Aturan: minimal 20 target, tiap kelas muncul ≥3 kali, dan hanya yang sudah diverifikasi.
