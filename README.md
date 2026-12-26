# wayangge

Mesin pengujian keamanan otonom. Default: menyerang, bukan sekadar memindai.

## Pakai
    wayangge                 # tanya target; kosong = mode ngobrol
    wayangge --fast --no-probe
    wayangge --profile <nama> --target <url> --print "<tugas>"
    wayangge --list-profiles

Mode: `hack` (default untuk target), `chat`. `WY_MODE` dihormati.

## Profil model
`~/.wayangge/profiles/<nama>.env` — `DARKCODE_BASE_URL`, `DARKCODE_MODEL`,
`ANTHROPIC_API_KEY`, `DARKCODE_MAX_TURNS`. Probe ber-cache 10 menit.

## Siklus kerja
`wy xp <teknik> <url>` → `verify.sh <tipe> <url> <param> <payload>` → `claim`
Tipe verify: git_exposure env_exposure backup_file dir_listing sqli_time
sqli_error xss lfi ssrf open_redirect cors default_creds crlf hostheader

## Sesi sendiri
`bash scripts/sess.sh <url>` — coba daftar/login, simpan cookie ke
`~/.wayangge/run/<host>/cookies.txt`. Shim memakai jar itu otomatis.

## ML
`darkcode/ml/` — bandit kontekstual. Outcome dicatat per langkah, `lessons`
disuntik ke prompt, ranking dipakai `next_tools`. Rotasi otomatis di 20 MB.

## Laporan
Struktur: Terverifikasi / Dugaan / Negatif / Langkah. Ditulis sekali di akhir,
diekspor ke `/mnt/g/wayangge/<host>/`.

## Peta
net/ recon/ verify/ data/ kb/ ui/ ops/ state/ profiles/ run/

## Etika & Legal

Tool ini hanya untuk:
- Aset milik sendiri
- Lab/CTF resmi (DVWA, TryHackMe, HackTheBox, Root-Me Challenges, Pentest-Ground)
- Engagement dengan izin tertulis (bug bounty, pentest kontrak)

**DILARANG** menggunakan terhadap target publik tanpa izin tertulis.
Pengguna bertanggung jawab penuh atas kepatuhan hukum (UU ITE, CFAA, dan
hukum siber di yurisdiksi masing-masing).

Tidak ada garansi. Lihat LICENSE.

## Konfigurasi

Salin `darkcode/scope.yaml.example` → `darkcode/scope.yaml` dan sesuaikan
dengan target lab/authorized kamu.

Export evidence default: `/tmp/wy/lab/loot/` (override via `WY_EXPORT`).

## Eval holdout

Jalankan dengan DB bandit kosong supaya ranking tidak terpengaruh outcome sesi sebelumnya:

    WY_BANDIT_DB=/tmp/holdout-empty.db python3 -m darkcode.ml.enhance.eval_holdout 5

Dengan DB kosong, hit@5 = 75% (3/4). Dengan bandit.db produksi yang sudah terisi
outcome sesi lain, hit@5 bisa turun karena ranking mengikuti outcome historis.
