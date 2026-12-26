# Keamanan

## Yang dilakukan wayangge ke target

Default read-only: GET/HEAD/OPTIONS, fuzz path dan parameter, payload XSS/SQLi/LFI/SSRF/SSTI, baca berkas publik (.git, .env, source map), tangkapan layar.

Destruktif hanya bila bukti dampak menuntut: unggah berkas, daftar akun, kirim email, ubah atau hapus data, brute di atas 500 kredensial.

## Izin

Mengetik target dianggap izin. Untuk aset pihak ketiga, ikuti aturan program bounty yang berlaku. Tidak ada penegakan scope otomatis.

## Kredensial

~/.wayangge menyimpan sesi, cookie, dan API key sebagai berkas biasa. Jangan commit. Di laporan secret dipotong 12 karakter; versi utuh hanya di loot/.

## Melaporkan bug wayangge

Issue dengan: commit (git rev-parse HEAD), perintah, keluaran bash scripts/check.sh, langkah reproduksi. Jangan sertakan API key.
