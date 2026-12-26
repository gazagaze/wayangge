# Arsitektur

Alur satu sesi, dari target sampai artefak.

    cli.py             argumen, mode (hack/scan/deep), profil
      boot.py          gerbang: tool wajib, binary, persona, mode
      agent/loop.py    mesin giliran: paksa, nudge, stagnasi, tenggat
        target._siapkan  root -> www -> http, deteksi host mati
        hunt/attack.py   katalog kelas bug, urut per teknologi
        ml/*             bandit memilih tool, reward per hasil
        tools/*          181 tool: recon, fuzz, injeksi, exploit, bukti
        tools/evidence   loot mentah + poc.sh + laporan + ekspor

## Batas modul

| Lapis | Boleh bergantung pada | Tidak boleh |
|---|---|---|
| tools/ | base, util | agent, hunt |
| hunt/ | tools, ml | agent |
| agent/ | semua | - |
| ml/ | util saja | tools, agent |

ml/ sengaja buta jaringan: menerima (tool, tech, exit, yield, verified, rank) dan mengembalikan peringkat. Semua I/O ada di tools/.

## Data

| Path | Isi | Umur |
|---|---|---|
| ~/.wayangge/kb/ml.db | arm bandit | permanen |
| ~/.wayangge/kb/outcomes.jsonl | log mentah untuk replay | dirotasi |
| ~/.wayangge/out/<host>/loot/ | body + poc.sh | per target |
| ~/.wayangge/out/<host>/reports/ | laporan md + tangkapan layar | per target |
| /mnt/g/wayangge/<host>/ | ekspor | per target |

## Titik keputusan

Tiga tempat menentukan arah, semuanya di agent/loop.py: _siapkan (target mati dipindah atau ditandai), paksa (tool teratas dari bandit), ladder.next_step (urutan langkah, menerima ml_order). Model memilih di antara ketiganya; kalau model diam, ketiganya jalan sendiri.
