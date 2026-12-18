# TikTok promotion rules (follow for every new clip)

Agreed with the owner on 2026-12-01. Every generated/scheduled clip must follow these.

1. **Hook in the first second.** Start directly on the strongest moment (drop, chorus, chopped hook). No quiet intros, no title cards, no silence before the drop.
2. **Short and loopable.** Default 8–15 s; seamless end→start where possible. Occasionally one longer clip as a control.
3. **Variety, not copies.** Each clip = new visual story / different song section / different on-screen text. Never near-duplicate templates (TikTok de-duplicates similar videos and flags mass AI spam). Aim for 20–30 distinct clips per song.
4. **Official sound.** Get each song into the TikTok sound library (distributor or SoundOn) so all views + UGC land on one sound page.
5. **Drive UGC.** Use danceable parts (jersey club post-chorus) as trend templates; captions that invite people to make their own video; consider paying nano creators (1–10K followers).
6. **Search-friendly captions.** Include searchable phrases (e.g. "night drive song", "late night love song") in caption and on-screen text. Exactly 3–5 hashtags.
7. **Engagement.** First comment = a question to viewers. Reply to comments in the first hour.
8. **Measure:** 3-second retention, completion, rewatches, shares, saves > likes. Compare length, song section, story, posting hour, caption.
9. **Paid:** promote only clips that already outperform organically ($10–20 test).
10. **Always label as AI** (`tiktokData.isAigc: true`).
11. No Russian text on screen.

Posting times: start with Metricool best times (10:00 / 18:00 Europe/Berlin), also test 19:00–22:00.

## Update 2026-12-02 (owner's decisions)
- **Realistic footage only.** No more drawn/neon/VHS graphics. Use free Adobe Stock real video (people/faces in the first frame), rendered by `tools/realistic/make.py` via GitHub Actions (push a job json to `jobs/`).
- **On-screen hook text from the first frame** (top third), e.g. "POV: he sends you this song at 3am".
- **Lyrics must match the singing exactly**: use `auto_lyrics: true` (timings from `tools/falling-into-you/lines.json`, made by forced alignment). Never place lyric lines by guesswork.
- Posting times: weekdays 12:00 and 18:00, Saturday 10:00 / 13:00 / 17:00 (Europe/Berlin).
- Account stats 2026-12-02: avg watch ~2 s, completion <5% on drawn clips; hook-first short clips did better.

## Update 2026-12-03 (retention data)
- Retention on 11–14 s clips: 1 s ≈ 58%, 2 s ≈ 26%, 3 s ≈ 16%, end ≈ 1% → stuck at ~250 test views.
- New default: **start exactly on the drop (song_start 133.3)**, **7.5 s loop**, big centered lyrics (98 px), close-up face in frame 1, hook text that invites replay/sharing.

## Update 2026-12-03 (no repeats)
- Never reuse a hook text or a stock clip that was already published. Before scheduling, check `tools/used.md`.

## Update 2026-12-04 (evening review)
- Drop-first loops get bigger test pools (up to 520 views) but the 1→2 s cliff remains (60–75% → 15–26%).
- Back-of-head first frame = worst clip (53/15/5%). Close-up faces only.
- Try artist-story hook text that takes 2–3 s to read (`hook_size: 70`).

## Update 2026-12-05 (release day review)
- Best: emotional close-ups + viewer-feeling hooks ("for the one you're thinking about": 3.5 s avg, 68/31/14%; "for the one you couldn't keep": 428 views).
- Worst: party / group / dance shots ("tag who this reminds you of": 54/15/4%). This song = sad romance, not party.
- Check source clip length (a 2nd segment past the end gives a short video). No smoking shots.

## Update 2026-12-06
- Artist-story 3-line hook ("I wrote this…") did not beat viewer-feeling hooks. Backlit/flare first frame = worst ever (46/5/2%). Lit faces on dark background only.
- Always verify the VIDEO stream is 7.5 s after render (short sources silently truncate).
- A/B on 12-08: chorus-2 drop (133.3) vs jersey post-chorus (224.5).

## Update 2026-12-07
- Best 3 s retention + completion so far: ONE continuous shot, person turns and looks INTO the camera (64/32/19%, 5.6% complete, +1 follower).
- Couple-kissing close-up = viewer watches from outside → weaker (54/24/10%).
- New default: single 7.5 s shot, eye contact, lit face on dark background; render 2 candidates per slot and pick by frames.

## Update 2026-12-08
- A/B song section: chorus-2 (133.3) 62/29/16% vs final post-chorus (224.5) 68/26/4% at s1/s2/s3 -> chorus holds 4x better at s3. Keep song_start 133.3 only.
- Best format remains single continuous shot, face turns/looks into camera (Dec 7: 64/32/19%, 5.6% complete).

## NEW FORMAT from 2026-12-18 (user-approved, old formats retired)
- AI cinematic story videos with the user's character CAMOR (reference tools/aichar/master.jpg).
- fal.ai: stills nano-banana/edit (ref), video hailuo-02 6s; RAW: scenes for crowd/fans without CAMOR (flux/dev).
- 7 scenes x 5.2 s, xfade 0.8 s (smooth dissolves, NO hard cuts), ~32 s, slow camera motion, NO text on video.
- Song 129.6 -> chorus (I never knew… → I'll keep falling into you). Grain 4, soft warm grade.
- Story = small emotional event at a huge concert (fan, couple, child, proposal, backstage walk). Captions short, no "out now".
- Cost ≈ $2.5–3 per video; fal Starter $20/month → ~1 video every 2–3 days unless budget raised.
- Clips cached in clipcache/<job>/ (re-render free). Do NOT post 50/51 (old style with subtitles).

## 2026-12-18 evening learnings
- 52 (32 s cinematic, slow wide opening): 238 views, avg 2.0 s, 0% full watch → viewers still leave at ~2 s; slow openings lose them.
- Lock In 01 (dark red): avg 2.9 s (best ever), first share ever.
- Change: start on the strongest close-up/emotional moment, song starts right on the vocal hook, 4 scenes (~18 s) → higher completion and ~$1.3/video (fits budget ~1/day).
- Test: night slot 03:00 (Dec 16 night post = 762 views).

## Trend formats to replicate (research 2026-12-18; re-check weekly: virlo.ai/trends, socialpilot.co/blog/tiktok-trends, blog.mean.ceo)
- AI concert stage (viral since Sept, ~6M views origin): 10 s, blue curved LED wall, truss, spotlights, phone-light crowd; wide → close-up lean → arm up on drop. → lock-in-02.
- "Theater audience going insane" (Gemini AI template): dark cinema audience reacting/crying/cheering at a giant screen showing the artist. → 54.
- "My person through every season" / "random day in…" month recaps: couple montage by season/month. → 53.
- Dark moody slow edits ("Music All Over Her Body"): fits Lock In.
- Wearing vs styling beat transition (fading): CAMOR hoodie → full look on Lock In drop (needs on-beat cut; user dislikes hard cuts → use quick 0.3 s flash dissolve).
