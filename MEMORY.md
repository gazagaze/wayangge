## WAJIB — BACA DULU, TIAP SESI, SEBELUM TOOL APA PUN
1. `wy router` — pilih tool dari situ, bukan dari perasaan.
2. Entry point tunggal: `wy recon|auth|spoof|redir|aad|browse|fetch|js|xp|chain|inject|device`.
3. Tool bawaan (header_audit/cors_check/xss_probe/http_methods) cuma orientasi. Bukan pengganti `wy`.
4. Alur: recon -> verify 2x -> `wy xp`. Berhenti di verify = gagal.
5. WAF blokir / butuh header asli: `wy browse <url>`, jangan curl.
6. Read-only bebas tanpa nanya. Tanya HANYA kalau: upload file, brute, claim takeover, hapus/ubah data.
7. Semua bukti ke /tmp/delen/loot/. Tiap klaim di laporan sebut path artefaknya.
]633;E;cat <<'H'\x0a## WAJIB — BACA DULU TIAP SESI\x0aSebelum recon apa pun: `cat darkcode/tool-router.yaml`.\x0aTool prioritas: `scripts/run.sh` (auth/spoof/redir/aad/recon/browse/fetch/js), `scripts/xp.sh` (git/env/cors/jwt/takeover/idor/fuzz/loot/default/xssinject/csrf/clickjack/hostheader/method), `scripts/chain.sh`, `scripts/inject.sh`.\x0aTool bawaan (header_audit/cors_check/xss_probe/http_methods) cuma buat orientasi cepat — bukan pengganti scripts/.\x0aAlur wajib: recon -> verify 2x -> `scripts/xp.sh`. Berhenti di verify = gagal.\x0aButuh header asli / WAF blokir: `scripts/bx.py`, jangan curl.\x0aH\x0a;e66fbd7b-8eff-4a48-a496-816f58fe23e2]633;C## WAJIB — BACA DULU TIAP SESI
Sebelum recon apa pun: `cat darkcode/tool-router.yaml`.
Tool prioritas: `scripts/run.sh` (auth/spoof/redir/aad/recon/browse/fetch/js), `scripts/xp.sh` (git/env/cors/jwt/takeover/idor/fuzz/loot/default/xssinject/csrf/clickjack/hostheader/method), `scripts/chain.sh`, `scripts/inject.sh`.
Tool bawaan (header_audit/cors_check/xss_probe/http_methods) cuma buat orientasi cepat — bukan pengganti scripts/.
Alur wajib: recon -> verify 2x -> `scripts/xp.sh`. Berhenti di verify = gagal.
Butuh header asli / WAF blokir: `scripts/bx.py`, jangan curl.
- Kalau curl kena 503/F5 atau butuh header asli: pakai `bash scripts/run.sh browse <url>`, jangan nyerah.
  Output di /tmp/delen/bx/ (net.log, state.json, dom.html). Replay: `python3 scripts/state2curl.py <url>`.
- Butuh evaluasi JS: `bash scripts/run.sh js <url> '<expr>'`.

## ATURAN EKSPLOITASI (recon selesai != tugas selesai)
- Tiap temuan TERVERIF WAJIB lanjut ke `bash scripts/xp.sh <tipe> <target>`. Berhenti di verify = gagal.
- Peta: git→git, env→env, cors→cors, jwt→jwt, takeover→takeover, idor→idor, 401/403→fuzz, form login→default.
- Default read-only. POST/PUT cuma kalau bukti dampak butuh. Destruktif (claim takeover, upload, hapus) minta izin dulu.
- Semua bukti mentah ke /tmp/delen/loot/. Tiap klaim di laporan wajib nyebut path artefaknya.
- Token di laporan dipotong 12 char + "...", yang utuh di loot.
- Butuh header asli / WAF blokir: scripts/bx.py, jangan curl.
- Simpan sesi: `python3 scripts/creds.py set <host> < json` (headers+cookies). Jangan pernah simpan di laporan.
- Verify satu-satu dilarang kalau kandidat > 3. Susun queue lalu `bash scripts/chain.sh q.txt [--yes]`.
- Queue = "tipe_verify url [param] [payload]", satu per baris. Tipe destruktif (takeover/default) butuh --yes.
- Hasil chain dibaca dari /tmp/delen/chain.log. Yang "DITUNDA" wajib dilaporkan ke user, bukan dijalankan sendiri.
