# DeltaQuant Pro v1.0.0 — Direct Delta Exchange India Crypto Algo APK

Built through GitHub Actions (Capacitor 6 + `setup-android.py`) with OTA update support, native exact-body HMAC-SHA256 HTTP bridge, custom adaptive launcher icon, and true edge-to-edge transparent system bars.

## Quick Setup on GitHub (Mobile-Friendly)
1. Create a new GitHub repo (e.g., `deltaquant-pro`).
2. Add `.github/workflows/build-apk.yml` (tiny 36-line workflow).
3. Upload `setup-android.py`, `index.html`, `app.html`, `version.json`, and `icon-512.png` to the repo root.
4. Open **Actions** tab → wait ~3 minutes → download `DeltaQuant-Pro-APK` and install `app-debug.apk`.

## Connecting Delta Exchange India
1. Open the app → **System** tab → tap **Check My IP** and copy your IPv4 address.
2. On Delta Exchange India → **API Management** → create/edit an API key with `Read Data` + `Trading` permissions and whitelist your IP.
3. Paste your API Key & Secret in **System** → tap **Run Test** under Live Delta API Diagnostics to verify green `OK` across all 5 endpoints.
4. Keep **Paper Mode (Safe)** ON while validating live signals; switch to **LIVE AUTO** only when ready for real orders.
