<!--
  ORBIT 07 — Orbital Research Monograph & Engineering Dossier
  Author: Prince Vyas (https://github.com/princevyas01)
  Developer / regeneration notes: docs/MAINTAINING.md
-->

<a href="https://princevyas.vercel.app">
  <img src="./assets/motion/hero.svg" alt="Prince Vyas — Software Engineering, Applied AI, and Real-Time 3D Web. MMCOE, Pune." width="100%" />
</a>

<p align="center">
  <a href="https://github.com/princevyas01?tab=overview"><img src="./assets/motion/stat-contributions.svg" alt="Contributions in the last year" width="19.2%" /></a>
  <a href="https://github.com/princevyas01?tab=overview"><img src="./assets/motion/stat-streak.svg" alt="Current contribution streak" width="19.2%" /></a>
  <a href="https://github.com/princevyas01?tab=repositories"><img src="./assets/motion/stat-repos.svg" alt="Public repositories" width="19.2%" /></a>
  <a href="https://github.com/princevyas01?tab=repositories&amp;q=&amp;sort=stargazers"><img src="./assets/motion/stat-stars.svg" alt="Stars across own non-fork repositories" width="19.2%" /></a>
  <a href="https://github.com/princevyas01?tab=followers"><img src="./assets/motion/stat-followers.svg" alt="GitHub followers" width="19.2%" /></a>
</p>

<p align="center">
  <sub>
    <a href="#01--overview"><code>01</code> Overview</a> &nbsp;&middot;&nbsp;
    <a href="#02--selected-work"><code>02</code> Selected Work</a> &nbsp;&middot;&nbsp;
    <a href="#03--instrument-bay"><code>03</code> Instrument Bay</a> &nbsp;&middot;&nbsp;
    <a href="#04--verification-ledger"><code>04</code> Verification</a> &nbsp;&middot;&nbsp;
    <a href="#05--credentials-ledger"><code>05</code> Credentials</a> &nbsp;&middot;&nbsp;
    <a href="#06--orbital-activity"><code>06</code> Activity</a> &nbsp;&middot;&nbsp;
    <a href="#07--communications"><code>07</code> Contact</a> &nbsp;&middot;&nbsp;
    <a href="https://princevyas.vercel.app"><strong>3D Portfolio &#8599;</strong></a>
  </sub>
</p>

<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `01` &mdash; Overview

Computer Engineering undergraduate at **Marathwada Mitra Mandal's College of Engineering (MMCOE), Pune** (`2024–2028`), focused on practical software engineering, applied machine learning, and procedural 3D graphics.

Across web (`React`, `Next.js`), Android (`Flutter`, `SQLite`, `llama.cpp`), and desktop (`Python`, `PyQt5`, `Win32`), the bias is consistent: **offline-first utility, audited data splits, deterministic fallbacks, and interfaces that stay fast without hiding behind cloud wrappers.** Currently studying **Web3 / decentralized applications** and **WebGPU / TSL shaders**.

| Field | Detail |
| :--- | :--- |
| **Base Station** | Pune, Maharashtra, India (`18°31′ N · 73°51′ E`) |
| **Availability** | Open to software engineering & applied AI internships / junior roles *(Remote or Pune)* |
| **Languages** | English *(Professional)* · Hindi *(Native)* · Marathi *(Fluent)* · Japanese *(Basic)* |
| **Working Style** | Communication · Adaptability · Continuous Learning · Team Collaboration |

<br />
<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `02` &mdash; Selected Work

Four featured engineering studies covering seven repositories, followed by three additional shipped builds.

### `01` &mdash; [FarmWatch AI](https://github.com/princevyas01/Farmwatch-AI) &nbsp;<sub>`AI & ML` &middot; `2026`</sub>

<img src="./assets/projects/plate-farmwatch.jpg" alt="FarmWatch AI field diagnosis UI, 11-class PlantDoc confusion matrix, and native Grad-CAM attention heatmap" width="100%" />

Unconstrained field-photo crop disease classification with a locally served **MobileNetV3-Small** model, Grad-CAM visual heatmaps, and safe non-chemical cultural advisories (low-confidence caution threshold at `< 60%`).

- **Leakage audit:** Hashed all **2,581** raw PlantDoc files via **SHA-256** to guarantee zero overlap across train (`951`), validation (`200`), and held-out test (`214`) splits.
- **Training & latency:** Two-stage transfer learning (frozen warmup, selective top-block unfreezing) lifted test accuracy from **27.10%** (`EnhancedCropCNN` baseline, `21.74%` F1) to **67.29%** (`144 / 214`) and **66.52% macro F1** with **0 starved classes**, running in **15.34 ms avg CPU forward latency**.
- **Verification:** `28 / 28` automated tests covering FastAPI endpoints, inference integrity, and Grad-CAM hooks.
- **Stack:** `PyTorch` · `MobileNetV3-Small` · `Grad-CAM` · `FastAPI` · `React 19` · `TypeScript` · `Tailwind CSS`

<br />

### `02` &mdash; [Story Continuation Generator](https://github.com/princevyas01/story-continuation-generator-) &nbsp;<sub>`AI & ML` &middot; `2026`</sub>

<img src="./assets/projects/plate-story.jpg" alt="Story Continuation Generator prompt studio with sampling controls and 2-layer LSTM training/validation loss curve" width="100%" />

Fully local **4.58M-parameter 2-layer stacked LSTM** language model served via FastAPI so readers can inspect and steer autoregressive sampling directly on CPU without hosted LLM APIs.

- **Tokenization & split discipline:** Custom **8,000-unit Byte-Level BPE** tokenizer over a `128`-token context window on **50,000 TinyStories** documents, enforcing strict `90 / 5 / 5` document-level splits before windowing (`45k / 2.5k / 2.5k`).
- **Iteration & controls:** Progressed from word-level `v1` and masked `v2` to raw-logit subword prediction `v3`, adding repetition penalties, special-token filtering, live `v2` vs `v3` model switching, request cancellation, and `Temperature` / `Top-K` / `Top-P` / `seed` sliders.
- **Measured outcome:** **`2.4181 nats/token`** held-out test loss, **`11.22` test perplexity**, and **`46.29%` next-token accuracy**.
- **Stack:** `TensorFlow / Keras` · `Byte-Level BPE` · `FastAPI` · `React` · `TypeScript` · `Pydantic`

<br />

### `03` &mdash; [Offline PDF Reader &amp; Companion](https://github.com/princevyas01/pdf) &nbsp;&amp;&nbsp; [Nudge 2.0](https://github.com/princevyas01/nudge) &nbsp;<sub>`MOBILE / ANDROID` &middot; `2026`</sub>

<img src="./assets/projects/plate-mobile.jpg" alt="Offline PDF Reader on-device OCR and llama.cpp architecture alongside Nudge 2.0 dark mode home and native alarm screens" width="100%" />

- **[Offline PDF Reader & Companion](https://github.com/princevyas01/pdf):** Zero-cloud Android (API 26+) document studio combining editorial reading, freehand markup, signatures, TTS, 6 PDF tools (merge, split, delete, target-size compress, encrypt, diff), **Google ML Kit Latin OCR**, and page-grounded Q&A via **`llama.cpp` + Qwen3 `0.6B / 1.7B` GGUF**. Implements chunked resumable downloads with **SHA-256 verification**, idle RAM unloading, and a deterministic offline fallback extractor when no weights are downloaded. *(`Flutter` · `Dart` · `SQLite` · `llama.cpp` · `ML Kit`)*
- **[Nudge 2.0](https://github.com/princevyas01/nudge):** Offline-first reminder & habit app separating exact native **Android `AlarmManager`** scheduling (full-screen ringing UI, snooze, custom tones) from gentle todo notifications, synchronized with `home_widget` home-screen widgets and **PBKDF2 / AES encrypted backup archives** with conflict policies (`skip`, `replace`, `keep`, `importAsCopy`). *(`Flutter` · `Provider` · `SQLite` · `Android`)*

<br />

### `04` &mdash; Web Systems &mdash; [LexiGuard](https://github.com/princevyas01/LexiGuard-) · [CarbonLens](https://github.com/princevyas01/Carbon-Footprint-Awareness-Platform) ([Live &#8599;](https://carbon-footprint-awareness-platforsdfsdfsd2736m-omega.vercel.app/)) · [StadiumPulse AI](https://github.com/princevyas01/stadiumpulse-ai) &nbsp;<sub>`WEB` &middot; `2026`</sub>

<img src="./assets/projects/plate-web.jpg" alt="LexiGuard contract risk interface, CarbonLens India CEA emissions dashboard, and StadiumPulse AI fan wayfinding portal" width="100%" />

- **[LexiGuard](https://github.com/princevyas01/LexiGuard-):** Evidence-first contract review across 5 workflows (`overview`, `17-category risk audit`, `diffing`, `grounded Q&A`, `checklists`). Pairs deterministic **BM25** retrieval with a **6-layer `EvidenceVerifier`** that rejects or downgrades any assertion whose `exactQuotedText` fails character-offset verification. Hardened with magic-byte checks, ZIP-bomb caps, XML prompt containment, CSP headers, DOMPurify, and `Vitest / Playwright / axe` tests.
- **[CarbonLens](https://github.com/princevyas01/Carbon-Footprint-Awareness-Platform)** ([Live on Vercel &#8599;](https://carbon-footprint-awareness-platforsdfsdfsd2736m-omega.vercel.app/))**:** Zero-signup offline-first PWA carbon tracker calibrated to the **India Central Electricity Authority (CEA) CO₂ Baseline Database** for state-level electricity factors rather than global averages. Includes Recharts comparisons, Eco Score XP streaks, PNG impact card export, and rate-limited Gemini 2.0 Flash tips with offline fallback.
- **[StadiumPulse AI](https://github.com/princevyas01/stadiumpulse-ai):** Three role-scoped portals (`/fan`, `/ops`, `/organizer`) combining AI wayfinding, live crowd density, transit ETAs, incident checklists, and KPI briefings. Every `/api/*` GenAI handler is bounded by **Zod** schemas and rate limits, verified with **`jest-axe`** accessibility checks and high-contrast mode.

<br />

### Additional Shipped Builds

| # | Repository | Domain | Engineering Summary | Stack |
| :-: | :--- | :---: | :--- | :--- |
| `05` | **[SpinWave](https://github.com/princevyas01/Music-Player)** | `Mobile` | Gapless offline Android audio player (`just_audio` + `audio_service`), persistent shuffle/queue sync matched by `sequenceState.currentSource` IDs, multi-band EQ, daily-bucketed analytics, and **71 passing tests** | `Flutter` · `Riverpod` · `Hive` |
| `06` | **[Desktop Companion Pet](https://github.com/princevyas01/companion)** | `Desktop` | Always-on-top Windows overlay with **14 interactive companions** (pure high-DPI `QPainter` vector + sprite animators), autonomous mood state machines, video-playback sleep detection, Pomodoro timer, and local REST HTML5 dashboard packaged via PyInstaller | `Python 3.13` · `PyQt5` · `Win32 API` |
| `07` | **[Portfolio Suite](https://github.com/princevyas01/portfolio)** | `3D Web` | Three interactive architectures: **ORBIT 07** (zero-runtime-dependency WebGL2 orbital shader archive, Lighthouse `99/100/100/100`), **Storybook Orrery** (`Three.js` + `WebGPU/TSL` solar system), **Sakura Isles** (HDR Three.js island + Web Audio score), plus **Pro Monochrome** | `Three.js` · `WebGL2` · `WebGPU / TSL` · `GSAP` |

<br />
<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `03` &mdash; Instrument Bay

<img src="./assets/motion/skill-atlas.svg" alt="Skill atlas: rotating concentric orbital rings for Frontend and Mobile, 3D Graphics and UI, Backend Data and AI, and active exploration in Web3, dApps, AI Agents, and WebGPU/TSL" width="100%" />

<br />
<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `04` &mdash; Verification Ledger

<img src="./assets/motion/benchmarks.svg" alt="Verified benchmarks: FarmWatch AI Scratch CNN 27.10% to MobileNetV3 67.29% accuracy and 21.74% to 66.52% macro F1; LSTM v3 4,577,088 params and 11.22 perplexity; SpinWave 71/71 and FarmWatch 28/28 tests, Top 400 PromptWars, CGPA 8.59 / 7.76" width="100%" />

<br />
<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `05` &mdash; Credentials Ledger

### Academic Timeline

| Period | Qualification | Institution | Verified Record |
| :--- | :--- | :--- | :--- |
| `2024 — 2028` | **B.Tech in Computer Engineering** | Marathwada Mitra Mandal's College of Engineering (MMCOE), Pune | FY CGPA **`8.59 / 10`** · SY CGPA **`7.76 / 10`** |
| `2024` | **Higher Secondary (12th HSC)** | Dr. Kalmadi Shamarao Junior College, Pune | Science (PCM) · **`67.67%`** |
| `2022` | **Secondary Education (10th SSC)** | Shri P. B. Jog English Medium School, Pune | Maths & Science · **`88.20%`** |

### Verified Certifications &amp; Achievements

| # | Credential / Achievement | Issuer | Date | Credential ID / Proof |
| :-: | :--- | :--- | :---: | :--- |
| `01` | **PromptWars Virtual — Top 400 Leaderboard (Challenge 3)** | Google for Developers / Hack2Skill | Nov 8, 2026 | `2026H2S06PWVCHL3-AT00124` |
| `02` | **PyTorch Deep Learning Masterclass** | Cursa | Oct 9, 2026 | `7914f474f0f39c1c98f938ce2fc5bf9c` |
| `03` | **Fundamentals of Google Cloud Program (5 Badges)** | Google Cloud / GeeksforGeeks | 2026 | 5 Badges Earned |
| `04` | **OCI 2025 AI Foundations Associate** | Oracle University | Dec 17, 2025 | `324566171OCI25AICFA` |

<details>
<summary>More certifications &amp; achievements (05–10)</summary>

<br />

| # | Credential / Achievement | Issuer | Date | Credential ID / Proof |
| :-: | :--- | :--- | :---: | :--- |
| `05` | **5-Day AI Agents Intensive Course with Google** | Kaggle / Google | Dec 18, 2025 | Completion Certificate |
| `06` | **Responsive Web Development (HTML5, CSS3, JS)** | Infosys Springboard | Apr 28, 2026 | Completion Certificate |
| `07` | **Beginning Responsive Web Development (HTML & CSS)** | Infosys Springboard | Apr 15, 2026 | Completion Certificate |
| `08` | **Build a Free Website with WordPress** | Coursera | Apr 30, 2026 | [`K8TJTCCBNF97` &#8599;](https://coursera.org/verify/K8TJTCCBNF97) |
| `09` | **Data Analytics Essentials** | MMCOE / Cisco Networking Academy | Apr 26, 2025 | Completion Certificate |
| `10` | **In-House Product Development Competition** | MMCOE, Pune | Mar 13, 2026 | Prototype Contributor |

</details>

<br />
<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `06` &mdash; Orbital Activity

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./profile-3d-contrib/orbit07-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./profile-3d-contrib/orbit07-light.svg" />
    <img alt="3D isometric contribution terrain" src="./profile-3d-contrib/orbit07-dark.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/princevyas01/princevyas01/output/github-snake-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/princevyas01/princevyas01/output/github-snake.svg" />
    <img alt="Contribution graph snake animation" src="https://raw.githubusercontent.com/princevyas01/princevyas01/output/github-snake-dark.svg" width="100%" />
  </picture>
</p>

<br />
<img src="./assets/motion/rule.svg" alt="" width="100%" />

## `07` &mdash; Communications

| Channel | Endpoint |
| :--- | :--- |
| **Email** | [`princevyas13456@gmail.com`](mailto:princevyas13456@gmail.com) |
| **Portfolio** | [`princevyas.vercel.app` &#8599;](https://princevyas.vercel.app) |
| **LinkedIn** | [`linkedin.com/in/prince-vyas-545398353` &#8599;](https://www.linkedin.com/in/prince-vyas-545398353) |
| **GitHub** | [`github.com/princevyas01` &#8599;](https://github.com/princevyas01) |

<br />

<img src="./assets/motion/footer.svg" alt="Prince Vyas — transmission waveform over planetary limb" width="100%" />
