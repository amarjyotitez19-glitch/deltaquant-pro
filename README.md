# DeltaQuant Pro v2.0.0 — 24/7 Cloud Quant Server + Android Direct API Remote

Runs 24/7 on your own VPS (even when your phone is off or mobile data is disconnected) and executes either **directly on Delta Exchange India v2 API** OR **through Tradetron (API OAuth Signal Bridge)** — controlled remotely from your Android APK.

## 1. Deploy the 24/7 Cloud Server (Ubuntu VPS / Oracle Free Tier / DigitalOcean)
```bash
git clone https://github.com/YOUR_USER/YOUR_REPO.git
cd YOUR_REPO/server
chmod +x install_vps.sh
./install_vps.sh
```
This installs FastAPI + Uvicorn as a 24/7 `systemd` service (`deltaquant.service`), opens port `8000`, and prints:
- **Server URL** (`http://<STATIC_IP>:8000`)
- **Admin Token** (`dq_...`)
- **Static IPv4** (whitelist once in Delta Exchange India API Management)

## 2. Build / OTA Update the Android APK on GitHub
- **Fresh APK**: Upload all files from `deltaquant-pro-v2.0-cloud.zip` (plus `.github/workflows/build-apk.yml`) to GitHub and download `DeltaQuant-Pro-APK` from **Actions**.
- **Already on v1.0.0 APK**: Upload just `app.html` and `version.json` to your GitHub `main` branch and tap **⬇ OTA** inside the app!
