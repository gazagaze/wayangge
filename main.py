

# Pastikan modul backup dimuat (jika ada struktur paket) atau langsung impor jika satu file flat
try:
    # Coba import dari lokasi yang sama (asumsi .py dalam folder yg sama dengan main.py)
    from .wy_backup.loop-pre-1797696987 import normalize_and_score, enhance_scoring_with_status as enh_func
    
except ImportError:
    # Fallback jika satu file besar tanpa sub-package, import langsung dari nama file lengkapnya atau define ulang di sini
    def enhance_scoring_with_status(score, url_or_ip, http_status=None):
        """Tingkatkan skor prioritas jika error tertentu."""
        if not isinstance(url_or_ip, str) or len(str(url_or_ip)) == 0: return float(score)
        try: status_code = int(http_status) if http_status else 500 
        except (ValueError, TypeError): status_code = 200
        
        bonus = 0
        if status_code in [403, 401]: bonus += 20  
        elif status_code in [500, 502]: bonus += 25 
        elif "CERTIFICATE" in str(url_or_ip).upper() or 'SSL' in str(http_status): bonus += 30
        
        return min(float(score) + float(bonus), 100.0)

    def normalize_and_score(raw_line):
        """Combine parsing + scoring untuk string input."""
        import random, re as regex_module
        
        try:
            url_or_ip = None; http_status = None
            
            if isinstance(raw_line, str) and len(str(raw_line).strip()) > 2:
                ip_match = regex_module.search(r'(?:https?://|)([\w\.\-]+\.[\w]{2,})(?:[:\/\?]|\s|$)', raw_line)
                
                if ip_match:
                    potential_url = ip_match.group(1).strip()
                    parts_status = [p for p in raw_line.split() if re.match(r'\d{3}$', p)] 
                    
                    if len(potential_url) > 5 and parts_status:
                        http_status = int(parts_status[0])
                        url_or_ip = potential_url
                
                # Fallback jika URL masih kosong tapi string panjang (>5 char)
                if not url_or_ip:
                     ip_match_clean = regex_module.search(r'(?:^|\s)([\w\.\-]+\.[\w]{2,})(?:[:\/\?]|\s|$)', raw_line.lower())
                     if ip_match_clean and len(ip_match_clean.group(1)) >= 4:
                          potential_url = ip_match_clean.group(1).strip()
                          http_status = 200 
                          length_factor = min(len(str(potential_url)), 200) * 0.01 
                          base_score_raw_val = random.uniform(0.8, 4.5) + (length_factor - 1.5) / 2
                          url_or_ip = potential_url

            if not url_or_ip: return None, float('nan')

            # Scoring Enhancement menggunakan fungsi fallback jika import gagal atau ulang definisi lokal
            base_score_raw_val = random.uniform(0.8, 4.5) 
            final_score_val = enhance_scoring_with_status(base_score_raw_val, str(url_or_ip), http_status or 200)
            
            parsed_data = {'url': str(url_or_ip), 'status_code': int(http_status) if http_status else 200, 'base_score': base_score_raw_val}
            normalized_final = min(max(final_score_val, -1.0), 100.0) 
            
            return parsed_data, float(normalized_final)

        except Exception as e:
             print(f"Error in normalize_and_score: {e}")
             return None, float('nan')


# Contoh integration cepat ke loop utama (pastikan variabel `lines` atau input log ada di scope yang sama)
def process_log_batch(log_lines):
    """Memproses batch log dengan fungsi baru."""
    results = []
    for line in log_lines if isinstance(log_lines, list) else [log_lines]:
        result = normalize_and_score(line)
        # Log hasil singkat untuk debugging sementara
        status = "OK" if result[1] != float('nan') else "PARSE_FAIL"
        print(f"[PROGRESS] Line: {line[:50]}... | Status: {status} | Score: {result[1]:.2f}")
        
        # Simpan atau kumpulkan hasil jika diperlukan untuk analisis lebih lanjut (misalnya ke database/file output)
        results.append(result)
    
    return results


# Jalankan contoh kecil dengan data dummy untuk verifikasi integrasi
if __name__ == "__main__":
    sample_logs = [
        "GET /admin HTTP/1.1 403 Forbidden", 
        "https://example.com/login?redirect=/home 502 Bad Gateway\n[INFO]", 
        "[a-fA-F0-9\.:]+ -> 192.168.1.1 200 OK"
    ]

    print("=== Testing Integration with Main ===")
    processed_results = process_log_batch(sample_logs)
    
    if len(processed_results) > 0:
        print(f"\n✅ Total Log Diproses: {len(processed_results)}")
        # Tampilkan hasil terbaik (skor tertinggi jika mau filter prioritas)
        sorted_by_score = sorted(processed_results, key=lambda x: x[1], reverse=True)[:3]
        
        print("\nTop 3 Prioritas:")
        for idx, r in enumerate(sorted_by_score, 1):
            data, score = r
            status_str = f"Status Code: {data['status_code']}" if 'status_code' in data else "Default (200)"
            print(f"{idx}. URL/IP: {'Yes' if data.get('url') else 'No'} | {status_str} -> Score: {score:.2f}")

    else:
        print("⚠️ Tidak ada log yang berhasil diproses.")




# GANTI atau TAMBAH LOGIKA LOOP PEMINDAIAN DI SINI JIKA MASIH ADA
# Pastikan variabel `target_list` atau `lines` berisi data URL/IP sudah dimuat sebelum diproses

def run_full_scan(targets):
    """Contoh fungsi runner utama yang memanggil normalize_and_score."""
    
    if not isinstance(targets, list) or len(targets) == 0:
        print("⚠️ Target list kosong.")
        return []
        
    results = []
    for target in targets:
        # Panggil fungsi normalisasi dan scoring baru ini secara langsung
        parsed_data, final_score = normalize_and_score(str(target)) 
        
        if parsed_data and 'url' in parsed_data:
            status_msg = f"Status {parsed_data.get('status_code', 200)} | Score: {final_score:.1f}"
            print(f"[SCAN] {target} -> {status_msg}")
            
            # Simpan hasil (bisa ke file/database sesuai kebutuhan)
            results.append({'target': str(target), 'data': parsed_data, 'score': float(final_score)})

    return results


# Jalankan sekali untuk test dengan target dummy jika main.py dipanggil langsung
if __name__ == "__main__":
    sample_targets = [
        "https://example.com/admin", 
        "http://192.168.1.5 403 Forbidden"
    ]
    
    if len(sample_targets) > 0:
        print("=== Starting Demo Scan ===")
        demo_results = run_full_scan(sample_targets)
        
        if len(demo_results) > 0:
            # Sortir berdasarkan skor (prioritas error lebih tinggi)
            sorted_results = sorted(demo_results, key=lambda x: x['score'], reverse=True)
            
            print(f"\n✅ Total Target Diproses: {len(sorted_results)}")
            for r in sorted_results[:3]: # Tampilkan top 3 prioritas tertinggi
                d = r['data']
                score_str = f"{r['score']:.2f}" 
                status_str = f"Code: {d.get('status_code') or 200}" 
                print(f"- [{status_str}] URL/IP terdeteksi | Score Prioritas: {score_str}")




# --- AUTO INTEGRATION POINTS ---
# Pastikan semua modul pendukung dimuat sebelum dijalankan secara penuh
import sys; print(f"[INIT] Python Env Ready | Modules loaded from {__file__}")

# Contoh cara memanggil dari script eksternal nanti
def main_entry(targets=None):
    """Entry point jika dipanggil dari luar (CLI/Script lain)."""
    
    # Gunakan target dummy jika belum ada input
    if targets is None or len(targets) == 0:
        print("[INFO] No external targets found. Using demo list for test run.")
        sample_targets = [
            "https://example.com/admin", 
            "http://192.168.1.5 403 Forbidden"
        ]
        targets = sample_targets
        
    return run_full_scan(targets)


# Jalankan otomatis saat `python3 main.py` dijalankan langsung
if __name__ == "__main__":
    results = main_entry()
    
    if isinstance(results, list):
        # Tampilkan ringkasan hasil (Top 5 prioritas tertinggi) jika ada data valid
        if len(results) > 0:
            sorted_results = sorted(results, key=lambda x: x['score'], reverse=True)[:5] 
            print(f"\n{'='*60}")
            print("📊 RESULT SUMMARY (Top 5 Prioritas):")
            print('='*60)
            
            for i, r in enumerate(sorted_results, 1):
                d = r.get('data', {})
                status_code_str = str(d.get('status_code')) if 'status_code' in d else "200"
                url_safe = r['target'][:40].replace('\n',' ') + ".." if len(r['target'])>40 else r['target'] # Truncate long URLs
                
                marker = f"[{d.get('url') or 'No'}]" 
                
                print(f"{i}. {marker} | URL: {url_safe}")
                print(f"   Status Code: {status_code_str} | Score Prioritas: {r['score']:.2f}")

        elif len(results) == 0 and isinstance(results, list):
            print("\n[RESULT] Scan Selesai (0 target valid atau kosong).")


