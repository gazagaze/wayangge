# Lapis ML

Tujuan: memilih tool berikutnya berdasarkan hasil nyata.

## Sinyal

ml/evidence.classify mengubah keluaran menjadi (yield, verified). verified hanya untuk tanda tegas. yield untuk hasil berguna yang belum temuan.

## Reward

Urutan: verified, lalu timeout ber-yield, lalu keluar non-nol, lalu skala yield. duplicate menurunkan, rank membagi dengan 1 + rank. rank diisi dari urutan eksekusi nyata di loop._invoke.

## Pemilihan

linucb + policy dengan prior berlapis global -> kasar per teknologi -> spesifik. TIER_MASS mengatur kecepatan pindah dari prior ke data. prefilter membuang tool yang argumennya mustahil diisi.

## Evaluasi

    .venv/bin/python scripts/ml.py migrate
    python3 scripts/eval.py --dir evalset/holdout -n 200 --seed 0

ndcg lebih penting dari SKOR: mengukur apakah tool yang benar ada di atas. Pembanding saat ini SKOR=0.225. Sesudah mengubah reward atau prior, jalankan eval dan scripts/ml_health.py. Kalau ndcg turun, kembalikan.

## Diagnosa

    .venv/bin/python scripts/ml_health.py

Menampilkan arm basi, tool kurang data, win-rate terendah.

## Aturan

- Jangan menaikkan R_VERIFIED tanpa eval.
- Jangan menghapus prior.
- Semua perubahan reward lewat tests/test_ml_contract.py.
