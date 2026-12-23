# Showcase & Proof Works

These rendered previews demonstrate real outputs produced using Graphy Studio across vertical brand ads, product motion iterations, social recuts, and voice-led tutorials. (Personal project build scripts are excluded; see [examples/](../examples/) for a minimal runnable timeline.)

## 1. Vertical Brand & Motion Reels (`weberaise/`)

| Preview | Duration / Format | What It Demonstrates |
|---|---|---|
| [midnight-v2.mp4](weberaise/midnight-v2.mp4) | 55.9s · 9:16 | Full Urdu voice-led storytelling reel: custom UI mockups (Instagram/WhatsApp/storefront), comic/sticker callouts, timed SFX, and burned-in captions. |
| [weberaise-waqt-v2.mp4](weberaise/weberaise-waqt-v2.mp4) | 60.0s · 9:16 *(web preview)* | Revised 60s full-length vertical watch-store ad with timed chat choreography, Roman Urdu kinetic phrases, and [weberaise-waqt-v2.ur.srt](weberaise/weberaise-waqt-v2.ur.srt). |
| [weberaise-short.mp4](weberaise/weberaise-short.mp4) | 19.6s · 9:16 *(web preview)* | Tight social cutdown opening directly on the repeated customer question and jumping to the website payoff ([weberaise-short.ur.srt](weberaise/weberaise-short.ur.srt)). |
| [weberaise-clean.mp4](weberaise/weberaise-clean.mp4) / [weberaise-review.mp4](weberaise/weberaise-review.mp4) | 35.9s · 9:16 | Clean vs. subtitled/watermarked delivery variants sharing one mastered audio mix ([weberaise.srt](weberaise/weberaise.srt)). |
| [weberaise-cover.png](weberaise/weberaise-cover.png) | 1080×1920 | Reel cover artwork. |

## 2. Studio Iteration & Critique Pilots (`pilots/`)

| Preview | Format | What It Demonstrates |
|---|---|---|
| [city-pulse-before.mp4](pilots/city-pulse-before.mp4) → [city-pulse-express.mp4](pilots/city-pulse-express.mp4) | 9:16 social recut | Tightening an unfocused motion study into an 8-second hook-first poll comparison with a 4-frame wipe and 1-beat music drop ([contact sheet](pilots/city-pulse-review.jpg)). |
| [orbit-v1.mp4](pilots/orbit-v1.mp4) → [orbit-v2.mp4](pilots/orbit-v2.mp4) | 9:16 product film | Moving from a static hardware finish swap (`v1`) to an environment-reactive concept (`v2`, *ORBIT • Sound has gravity*) driven by an 80 BPM score ([contact sheet](pilots/orbit-v2-review.jpg)). |
| [one-beat-out.mp4](pilots/one-beat-out.mp4) | 16:9 tutorial | Educational edit combining Kokoro offline TTS, captured [beat.html](../beat.html) browser states, and synchronized A/B audio examples. |

## 3. Runnable Starter Example (`../examples/`)

Run the included self-contained timeline right away after setup:

```sh
./studio preflight examples/cut/edit.json
./studio preview examples/cut/edit.json
```

Or open [examples/press-final.mp4](../examples/press-final.mp4) (HyperFrames/GSAP kinetic study) and [examples/sky.png](../examples/sky.png) (Opus still render).
