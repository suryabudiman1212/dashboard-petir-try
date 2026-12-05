"""
api_health.py
─────────────
Monitor status kesehatan semua API yang digunakan dashboard.
Cek apakah setiap API aktif, berapa response time-nya, dan
kapan terakhir berhasil.

API yang dipantau:
  1. OpenWeatherMap   – Data cuaca real-time
  2. Open-Meteo       – Data tanah & lingkungan
  3. BMKG Prakiraan   – Prakiraan cuaca lokal
  4. BMKG CAP         – Peringatan dini bencana
  5. NASA CHIRPS      – Data curah hujan historis
  6. Supabase         – Database penyimpanan
  7. Telegram Bot     – Notifikasi
"""

import os
import time
import requests
from datetime import datetime, timezone, timedelta

# ─── LOAD .env JIKA ADA (untuk development lokal) ─────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

WIB = timezone(timedelta(hours=7))

# ─── CONFIG ────────────────────────────────────────────────────────────────────
LAT, LON = -6.6121, 106.7231

# Dibaca dinamis setiap kali fungsi check dipanggil (bukan saat import)
# agar nilai dari .env file selalu terbaca dengan benar
def _get_openweather_key():  return os.getenv("OPENWEATHER_API_KEY", "")
def _get_telegram_token():   return os.getenv("TELEGRAM_BOT_TOKEN",  "")
def _get_supabase_url():     return os.getenv("SUPABASE_URL",         "")
def _get_supabase_key():     return os.getenv("SUPABASE_ANON_KEY",    "")
def _get_tomorrow_key():     return os.getenv("TOMORROW_API_KEY",     "")

# ─── HELPER ────────────────────────────────────────────────────────────────────
def _check(name, url, headers=None, timeout=8, method="GET",
           expected_status=200, label_ok="Online", label_fail="Offline"):
    """Cek satu endpoint — return dict status."""
    start = time.time()
    try:
        r = requests.request(method, url, headers=headers,
                             timeout=timeout, allow_redirects=True)
        elapsed = round((time.time() - start) * 1000)  # ms
        ok      = r.status_code == expected_status

        return {
            "name":        name,
            "status":      "online" if ok else "error",
            "label":       label_ok if ok else f"HTTP {r.status_code}",
            "response_ms": elapsed,
            "checked_at":  datetime.now(WIB).strftime("%H:%M:%S WIB"),
            "status_code": r.status_code,
            "error":       None,
        }
    except requests.Timeout:
        return _err(name, "Timeout", time.time() - start)
    except requests.ConnectionError:
        return _err(name, "Connection Error", time.time() - start)
    except Exception as e:
        return _err(name, str(e)[:50], time.time() - start)

def _err(name, msg, elapsed=0):
    return {
        "name":        name,
        "status":      "offline",
        "label":       msg,
        "response_ms": round(elapsed * 1000),
        "checked_at":  datetime.now(WIB).strftime("%H:%M:%S WIB"),
        "status_code": None,
        "error":       msg,
    }

def _skip(name, reason):
    return {
        "name":        name,
        "status":      "unknown",
        "label":       f"Tidak dikonfigurasi ({reason})",
        "response_ms": 0,
        "checked_at":  datetime.now(WIB).strftime("%H:%M:%S WIB"),
        "status_code": None,
        "error":       None,
    }

# ─── CEK TIAP API ──────────────────────────────────────────────────────────────
def check_openweathermap():
    key = _get_openweather_key()
    # Jika user memasukkan URL lengkap bukan key, skip
    if not key or key in ("YOUR_OPENWEATHER_API_KEY", "isi_api_key_openweathermap_disini",
                          "GANTI_DENGAN_API_KEY_DARI_OPENWEATHERMAP") or key.startswith("http"):
        return _skip("OpenWeatherMap", "API Key belum diset")
    url = (f"https://api.openweathermap.org/data/2.5/weather"
           f"?lat={LAT}&lon={LON}&appid={key}&units=metric")
    return _check("OpenWeatherMap", url)

def check_openmeteo():
    url = (f"https://api.open-meteo.com/v1/forecast"
           f"?latitude={LAT}&longitude={LON}&current=temperature_2m")
    return _check("Open-Meteo", url)

def check_bmkg_prakiraan():
    url = "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=32.01.30.2005"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; DashboardPetir/1.0)",
        "Accept":     "application/json",
        "Referer":    "https://data.bmkg.go.id/",
    }
    return _check("BMKG Prakiraan", url, headers=headers)

def check_bmkg_cap():
    url = ("https://raw.githubusercontent.com/infoBMKG/data-cap/main"
           "/32/3201/320121.xml")
    r = _check("BMKG CAP", url, expected_status=200)
    # 404 = tidak ada peringatan aktif (normal, bukan error)
    if r["status_code"] == 404:
        r["status"] = "online"
        r["label"]  = "Online (Tidak ada peringatan aktif)"
    return r

def _clean_supabase_url(surl):
    """Strip /rest/v1/ suffix jika user memasukkan URL yang terlalu panjang."""
    surl = surl.rstrip("/")
    for suffix in ("/rest/v1", "/rest"):
        if surl.endswith(suffix):
            surl = surl[: -len(suffix)]
    return surl.rstrip("/")

def check_chirps():
    # Cek data CHIRPS via Supabase (data sudah tersimpan di DB lokal)
    surl = _clean_supabase_url(_get_supabase_url())
    skey = _get_supabase_key()
    if not surl or surl in ("YOUR_SUPABASE_URL", "https://xxxxxxxxxxx.supabase.co"):
        return _skip("NASA CHIRPS", "Supabase URL belum diset")
    url = (f"{surl}/rest/v1/rainfall_daily"
           f"?select=date,rainfall_mm&order=date.desc&limit=1")
    headers = {
        "apikey":        skey,
        "Authorization": f"Bearer {skey}",
    }
    r = _check("NASA CHIRPS", url, timeout=10, headers=headers)
    # 404 = tabel belum ada di Supabase (bukan error jaringan)
    if r.get("status_code") == 404:
        r["status"] = "unknown"
        r["label"]  = "Tabel belum dibuat"
    # 401 = key salah atau tabel belum ada dengan RLS
    elif r.get("status_code") == 401:
        r["status"] = "unknown"
        r["label"]  = "Tabel belum dikonfigurasi"
    r["desc"] = "Data CH harian"
    return r

def check_tomorrow():
    """Cek koneksi Tomorrow.io API."""
    key = _get_tomorrow_key()
    if not key or key in ("isi_api_key_tomorrow_disini",):
        return _skip("Tomorrow.io", "API key belum diset")
    url = f"https://api.tomorrow.io/v4/weather/realtime?location=-6.6121,106.7231&apikey={key}&units=metric"
    return _check("Tomorrow.io", url, timeout=10)

def check_supabase():
    surl = _clean_supabase_url(_get_supabase_url())
    skey = _get_supabase_key()
    if not surl or surl in ("YOUR_SUPABASE_URL", "https://xxxxxxxxxxx.supabase.co"):
        return _skip("Supabase", "URL belum diset")
    # Gateway Supabase mewajibkan header apikey meskipun pada endpoint /auth/v1/health
    health_url = f"{surl}/auth/v1/health"
    headers = {"apikey": skey} if skey else None
    r = _check("Supabase", health_url, headers=headers, expected_status=200, label_ok="Online", timeout=8)
    return r

def check_telegram():
    token = _get_telegram_token()
    if not token or token in ("YOUR_TELEGRAM_BOT_TOKEN", "1234567890:ABCDEfghijklmnopqrstuvwxyz"):
        return _skip("Telegram Bot", "Token belum diset")
    url = f"https://api.telegram.org/bot{token}/getMe"
    return _check("Telegram Bot", url)

# ─── CEK SEMUA SEKALIGUS ───────────────────────────────────────────────────────
def check_all_apis() -> dict:
    """
    Cek semua API sekaligus dan return ringkasan status.
    Dijalankan secara berurutan (bukan parallel) agar tidak overload.
    """
    results = {
        "openweathermap": check_openweathermap(),
        "openmeteo":      check_openmeteo(),
        "bmkg_prakiraan": check_bmkg_prakiraan(),
        "bmkg_cap":       check_bmkg_cap(),
        "chirps":         check_chirps(),
        "tomorrow":       check_tomorrow(),
        "supabase":       check_supabase(),
        "telegram":       check_telegram(),
    }

    # Hitung ringkasan
    total   = len(results)
    online  = sum(1 for r in results.values() if r["status"] == "online")
    offline = sum(1 for r in results.values() if r["status"] == "offline")
    error   = sum(1 for r in results.values() if r["status"] == "error")
    unknown = sum(1 for r in results.values() if r["status"] == "unknown")

    # Overall status
    if offline + error == 0:
        overall = "all_online"
        overall_color = "#22c55e"
        overall_msg   = f"Semua {online} API online ✅"
    elif online == 0:
        overall = "all_offline"
        overall_color = "#ef4444"
        overall_msg   = "Semua API tidak dapat diakses ❌"
    else:
        overall = "partial"
        overall_color = "#f59e0b"
        overall_msg   = f"{online} Online · {offline+error} Bermasalah ⚠️"

    return {
        "results":       results,
        "summary": {
            "total":         total,
            "online":        online,
            "offline":       offline,
            "error":         error,
            "unknown":       unknown,
            "overall":       overall,
            "overall_color": overall_color,
            "overall_msg":   overall_msg,
            "checked_at":    datetime.now(WIB).strftime("%d %b %Y %H:%M:%S WIB"),
        }
    }

# ─── TEST MANUAL ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("🔍 API Health Check — Dashboard Petir Dramaga")
    print("=" * 55)

    results = check_all_apis()
    summary = results["summary"]

    STATUS_ICON = {
        "online":  "✅",
        "offline": "❌",
        "error":   "⚠️",
        "unknown": "⬜",
    }

    for key, r in results["results"].items():
        icon = STATUS_ICON.get(r["status"], "❓")
        ms   = f"{r['response_ms']}ms" if r["response_ms"] > 0 else "-"
        print(f"  {icon} {r['name']:<20} {r['label']:<35} {ms}")

    print(f"\n{'─'*55}")
    print(f"  {summary['overall_msg']}")
    print(f"  Dicek: {summary['checked_at']}")
