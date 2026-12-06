# Greyish-wolf (`@dreamworldstales`) — 100% Cloud Automation Setup (3-Minute Guide)

Your video pipeline runs **completely in the cloud on GitHub Actions**—no local PC uptime, no Windows Task Scheduler, and zero electricity/GPU load at home. Every day at **09:00 AM IST** (`03:30 UTC`), GitHub builds a brand-new 60 FPS Roblox-style 3D storytime Short (~95–110s), burns in bold 1–2 word captions, uploads it to YouTube (`@dreamworldstales`) as `private`, and schedules it to publish automatically at **11:00 AM IST** sharp.

---

## Step 1: Get Your YouTube OAuth Credentials (One Time, ~2 Minutes)
1. Go to [Google Cloud Console](https://console.cloud.google.com/) and select (or create) a project.
2. Enable **YouTube Data API v3**.
3. Go to **APIs & Services → OAuth consent screen**:
   - Choose **External**, add your YouTube Google account (`@dreamworldstales`) under **Test users**, and save.
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**:
   - Application type: **Desktop app**
   - Download the JSON file and save it locally as:
     `C:\Users\Busifrog\InThisTownBot\credentials\client_secret.json`
5. Generate your refreshable `token.json` once on your PC:
   ```powershell
   cd C:\Users\Busifrog\InThisTownBot
   python get_youtube_token.py
   ```
   Sign in with your **Greyish-wolf (`@dreamworldstales`)** channel account in the browser window that opens. It saves `credentials\token.json`.

---

## Step 2: Push Repo to GitHub & Add 2 Secrets (~1 Minute)
1. Create a **Private** GitHub repository (e.g., `InThisTownBot`).
2. Push this initialized Git repo to GitHub:
   ```powershell
   cd C:\Users\Busifrog\InThisTownBot
   git remote add origin https://github.com/<YOUR_USERNAME>/InThisTownBot.git
   git branch -M main
   git push -u origin main
   ```
   *(Your `.gitignore` automatically blocks `credentials/*.json` from ever being pushed publicly.)*
3. In your GitHub repo, open **Settings → Secrets and variables → Actions → New repository secret** and paste these **2 required secrets**:
   - **`YT_CLIENT_SECRET_JSON`** → Full JSON contents of `credentials\client_secret.json`
   - **`YT_TOKEN_JSON`** → Full JSON contents of `credentials\token.json`
4. *(Optional)* Add **`GEMINI_API_KEY`** or **`OPENAI_API_KEY`** if you want live AI story generation on top of the built-in non-repeating multi-arc story engine.

---

## Step 3: Trigger Episode #1 From Anywhere!
- Open the **Actions** tab on GitHub (even from your phone!) → **Daily Greyish-wolf 60 FPS YouTube Short** → **Run workflow**.
- From then on, it runs **automatically every morning at 09:00 AM IST** (`03:30 UTC`), logs the episode in `episodes/history.json` so plots never repeat, backs up the `.mp4` as a 7-day artifact, and publishes publicly at **11:00 AM IST** daily.
