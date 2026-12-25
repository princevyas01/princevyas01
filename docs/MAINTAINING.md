# Maintaining This Profile Repository

Developer notes moved out of `README.md` so the public profile stays focused as an engineering dossier.

## Automated Activity Assets

The contribution terrain and snake animations are generated inside this repository via scheduled GitHub Actions so profile rendering does not depend on paused third-party Vercel instances or shared API rate limits:

- **Live stat buttons (`.github/workflows/live-stats.yml`):** Runs every 6 hours (`cron: "0 */6 * * *"`), queries the official GitHub GraphQL API (Python stdlib only — zero `pip install` needed), writes `data/github-stats.json`, and redraws `assets/motion/stat-*.svg` using pre-subsetted fonts in `scripts/embedded_fonts.py`. Works out of the box with `GITHUB_TOKEN` for public stats; optionally add a `STATS_TOKEN` secret (`read:user`) to include private contributions.
- **3D contribution terrain (`.github/workflows/profile-3d.yml`):** Uses `yoshi389111/github-profile-3d-contrib@latest` with `SETTING_JSON: conf/github-profile-3d-contrib.json`, outputting `profile-3d-contrib/orbit07-dark.svg` and `profile-3d-contrib/orbit07-light.svg`.
- **Contribution snake (`.github/workflows/snake.yml`):** Uses `Platane/snk/svg-only@v3` pushing `github-snake.svg` (light) and `github-snake-dark.svg` (dark) to the `output` branch in `ORBIT 07` colors.

Make sure **Settings → Actions → General → Workflow permissions** is set to **Read and write permissions**, then trigger both workflows once manually from the **Actions** tab after pushing to `main`.

## Regenerating Static & Animated Assets

Shared palette tokens, identity strings, skill rings, and verified metrics live in `scripts/profile_data.py`.

```bash
pip install numpy pillow fonttools brotli playwright
python scripts/build_plates.py          # Static JPG/PNG fallbacks in assets/
python scripts/build_motion.py --all    # Self-contained animated SVGs in assets/motion/
```

Fonts are loaded from local cache or extracted from `feat/optical-bench:public/fonts` (`Archivo`, `Instrument Serif Italic`, `Source Serif 4`, `IBM Plex Mono`).

## Optional Self-Hosted Stats Cards

Public `github-readme-stats.vercel.app` and legacy `activity-graph.vercel.app` endpoints frequently hit pauses or rate limits. If you ever want live numeric cards, fork `anuraghazra/github-readme-stats` to your own Vercel account with `PAT_1` and embed:

```html
<p align="center">
  <img height="168" src="https://YOUR-INSTANCE.vercel.app/api?username=princevyas01&show_icons=true&hide_border=true&bg_color=070b12&title_color=83bec5&icon_color=d98d5e&text_color=eef2f4&border_color=1c2a36" alt="GitHub Stats" />
  <img height="168" src="https://YOUR-INSTANCE.vercel.app/api/top-langs/?username=princevyas01&layout=compact&hide_border=true&bg_color=070b12&title_color=83bec5&text_color=eef2f4" alt="Top Languages" />
</p>
```

## Pending Link Cleanup

- Assign a clean Vercel domain/alias for **CarbonLens** (currently `https://carbon-footprint-awareness-platforsdfsdfsd2736m-omega.vercel.app/`) and update both links in `README.md`.
- Add direct verification URLs for **Cursa (`02`)** and **Infosys Springboard (`06`, `07`)** certificates if you obtain shareable verify links.
