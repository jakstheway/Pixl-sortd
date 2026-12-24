# Universal editorial layer

Every shot gets one **role**, one **shot_size**, one **angle**, one **movement**, a list of **people**,
`talking` true/false, and zero or more **quality** flags. Use the exact slugs below.

## Role (what the editor will use it for)

| slug | meaning |
|---|---|
| `a-roll` | the main spoken content: interview, piece-to-camera, testimonial, podcast |
| `talking-head` | a person speaking toward/near camera, framed MCU–CU (a kind of A-roll) |
| `interview` | subject speaking to an off-camera interviewer, eyeline off-lens |
| `piece-to-camera` | host/creator speaking straight to lens |
| `vox-pop` | quick street/attendee interviews |
| `voiceover-bed` | footage clearly shot to sit under narration |
| `b-roll` | supporting visuals of the subject (generic; prefer a specific one below) |
| `establishing` | wide shot that sets the location (exteriors, skylines, signage, room wides) |
| `detail` | close-up of texture, product feature, hands, ingredient |
| `insert` | tight functional shot that explains an action (button press, pour, cut) |
| `cutaway` | something adjacent the editor can cut to (crowd, sign, clock, reaction) |
| `reaction` | a person reacting (laugh, nod, surprise, tasting face) |
| `process` | step-by-step action (cooking, building, applying makeup) |
| `reveal` | camera move or action that uncovers the subject (door open, pull back, lid lift) |
| `transition` | whip pans, lens-cover wipes, match-cut candidates, speed ramps, light leaks |
| `hero` | the money shot: best-looking, most on-brief frame of the subject |
| `walk-and-talk` | subject talks while moving |
| `pov` | first-person / GoPro / phone-in-hand perspective |
| `screen` | screen recording or a screen filmed on camera |
| `graphics-plate` | clean frame with negative space intended for titles/text |
| `bts` | behind the scenes: crew, set-up, gear, the making-of |
| `blooper` | flubbed take, laughter breaking, mistakes (keep! great for socials) |
| `slate` | clapperboard, test chart, "rolling" shots, colour cards |
| `junk` | pocket shots, lens cap, ground by accident, <0.5 s fragments |

## Shot size

`extreme-wide` (EWS) · `wide` (WS/LS) · `full` (head-to-toe) · `medium-wide` (knees up / cowboy) ·
`medium` (waist up) · `medium-close` (chest up) · `close` (face / object fills frame) ·
`extreme-close` (eyes, texture, macro) · `two-shot` · `group` · `over-the-shoulder` · `insert-macro`

## Angle

`eye-level` · `high` · `low` · `overhead` (top-down / flat-lay) · `birds-eye` (drone, very high) ·
`dutch` · `profile` · `three-quarter` · `rear` · `pov` · `selfie` · `worms-eye`

## Movement

Use the analyzer's `motion_label` as a hint, then name the actual move:
`static` (tripod) · `handheld` · `gimbal-glide` · `pan` · `tilt` · `push-in` · `pull-out` ·
`tracking` · `orbit` · `crane-jib` · `drone-fly` · `zoom` · `whip` · `rack-focus` · `timelapse` ·
`hyperlapse` · `slow-motion` (high fps source, >= 50 fps) · `speed-ramp`

## People

- Build `people` in labels.json as a registry the first time you see each recurring person:
  `"person-a": {"desc": "woman, 30s, red blazer, curly black hair", "role": "host", "seen_in": [...]}`.
- Re-use the same id across clips. Clothing changes between days: match on face/hair/build, and note
  the outfit change in `desc`.
- Roles: `host`, `interviewee`, `client`, `chef`, `agent`, `model`, `customer`, `crew`, `crowd`,
  `kid`, `couple`, `officiant`, `performer`, `athlete`, `guest`, `unknown`.
- `talking: true` needs visual mouth movement **and** `audio_activity >= 0.4` (or speech in the
  transcript). Mouth moving with silent audio = `talking: false`, tag `mos` (shot without sound).

## Quality flags

`soft-focus` · `missed-focus` · `motion-blur` · `shaky` · `underexposed` · `overexposed` ·
`blown-highlights` · `mixed-white-balance` · `noisy` · `lens-flare-good` · `lens-flare-bad` ·
`dirty-lens` · `obstruction` · `crooked-horizon` · `wind-noise` · `clipped-audio` · `no-audio` ·
`mos` · `vertical` · `horizontal` · `square` · `slow-mo-source` · `log-profile` (flat, needs grade) ·
`hdr` · `best-take` · `duplicate` · `near-duplicate` · `too-short`

`keep` (clip level): `true` (usable), `false` (junk/duplicate), or `"maybe"`.

## Special folders that always exist when relevant

- `a-roll/<person-id>/` every talking take of each speaker
- `_selects/` hero + best-take shots across all categories (symlinks/copies)
- `_rejects/` junk, duplicates, unusable
- `_unsorted/` anything that failed to decode or you could not classify
- `_photos/` mirrors the same domain tree for stills when the job mixes photos and video
