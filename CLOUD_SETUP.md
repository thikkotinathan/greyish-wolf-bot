# Greyish-wolf (`@dreamworldstales`) — Hybrid Local GPU + Cloud Fallback Automation Setup

`InThisTownBot` uses a hybrid setup across two workers:
1. **Local GTX 1080 Ti Queue Worker (`GreyishWolf-GPU-Queue-Worker`)**: Renders `1080x1920 @ 60 FPS` Shorts silently in the background whenever your Windows PC is on and pre-schedules upcoming 4-hour IST slots (**12 AM, 4 AM, 8 AM, 12 PM, 4 PM, 8 PM IST**).
2. **GitHub Actions Cloud Fallback (`.github/workflows/greyish_wolf_shorts.yml`)**: Runs staggered 6x/day (`43 17,21,1,5,9,13 * * *` UTC) on `ubuntu-latest` CPU + `xvfb-run` + Mesa `llvmpipe` (`540x960 @ 24 FPS`, `1` sample, `4` parallel shards).
   - If your local PC already filled the upcoming 4h IST slot (`episodes/history.json` or YouTube Studio `publishAt`), cloud preflight exits cleanly in seconds without duplicate uploads.
   - If your PC was off and the next slot is open, the cloud runner generates, renders, verifies `review_frames.py --strict`, uploads to YouTube, and commits updated `episodes/history.json` & `LEARNED_LESSONS.md` back to `main`.

---

## Step 1: Prevent 7-Day OAuth Expiration + Re-Authenticate YouTube OAuth
Google Cloud OAuth apps left in **"Testing"** publishing status expire refresh tokens every **7 days** (`invalid_grant: Token has been expired or revoked.`).

1. Open [Google Cloud Console -> OAuth consent screen](https://console.cloud.google.com/apis/credentials/consent) for project **`beaming-set-406011`** (`client_id`: `440795815688-...`) and click **Publish App** (status -> **In production**; you can continue using Desktop OAuth for `@dreamworldstales` without submitting verification for sensitive scopes just click through the unverified app warning once when signing in).
2. Refresh local credentials (`credentials\token.json`) for **Greyish-wolf (`@dreamworldstales`, channel `UCBPLnAIyWhVqjn3SxXRGAIA`)**:
   ```powershell
   cd C:\Users\Busifrog\InThisTownBot
   Remove-Item credentials\token.json -Force -ErrorAction SilentlyContinue
   python youtube_uploader.py --auth --expected-channel-id UCBPLnAIyWhVqjn3SxXRGAIA
   ```
3. Verify locally without opening a browser:
   ```powershell
   python youtube_uploader.py --verify-auth --expected-channel-id UCBPLnAIyWhVqjn3SxXRGAIA
   python youtube_uploader.py --diagnostics
   ```

---

## Step 2: Sync GitHub Repository Secrets (`thikkotinathan/greyish-wolf-bot`)
Both local `credentials\*.json` and GitHub Secrets must hold the fresh token.

**Option A — One-line PowerShell sync via GitHub CLI (`gh`):**
```powershell
cd C:\Users\Busifrog\InThisTownBot
Get-Content credentials\client_secret.json -Raw | gh secret set YOUTUBE_CLIENT_SECRET_JSON -R thikkotinathan/greyish-wolf-bot
Get-Content credentials\token.json -Raw | gh secret set YOUTUBE_TOKEN_JSON -R thikkotinathan/greyish-wolf-bot
Get-Content credentials\client_secret.json -Raw | gh secret set YT_CLIENT_SECRET_JSON -R thikkotinathan/greyish-wolf-bot
Get-Content credentials\token.json -Raw | gh secret set YT_TOKEN_JSON -R thikkotinathan/greyish-wolf-bot
```

**Option B — GitHub Web UI:**
Open `https://github.com/thikkotinathan/greyish-wolf-bot/settings/secrets/actions` and update:
- `YOUTUBE_CLIENT_SECRET_JSON` (and/or `YT_CLIENT_SECRET_JSON`) <- full contents of `credentials\client_secret.json`
- `YOUTUBE_TOKEN_JSON` (and/or `YT_TOKEN_JSON`) <- full contents of `credentials\token.json`
- Optional LLM keys: `GEMINI_API_KEY`, `OPENAI_API_KEY`

---

## Step 3: Trigger a Manual Cloud Test Run
Once secrets are synced:
```powershell
gh workflow run greyish_wolf_shorts.yml -R thikkotinathan/greyish-wolf-bot -f skip_upload=false
```
Or open the **Actions** tab on GitHub -> **Greyish-wolf Cloud Fallback Shorts** -> **Run workflow**.
