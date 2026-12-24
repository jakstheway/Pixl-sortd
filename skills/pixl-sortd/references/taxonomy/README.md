# Pixl-Sortd taxonomy

The taxonomy is how Pixl-Sortd "thinks like an editor". It has two layers, and every shot gets both:

1. **Universal editorial layer** (`universal.md`). Applies to all footage regardless of subject:
   the shot's *role* in an edit (A-roll, B-roll, establishing, insert, talking head...), its *shot size*,
   *angle*, *camera movement*, *people*, and *quality flags*.
2. **Domain layer** (one file per domain). What the shot is *of*: `food/pizza/cheese-pull`,
   `real-estate/kitchen/island`, `wedding/ceremony/ring-exchange`...

A shot's folder path comes from its **domain category**; its editorial role, size, angle and movement
become tags and filename suffixes. Talking-head A-roll is the exception: it is filed under
`a-roll/<person>` so editors find every take of each speaker in one place.

## Loading rule (progressive disclosure)

Do not read every file. Read `universal.md` always, then only the 1–3 domain files that match what
you see on the overview sheets. If nothing fits, use `general.md` and invent categories following the
naming rules below.

| File | Covers |
|---|---|
| `universal.md` | roles, shot sizes, angles, movement, people, quality, junk |
| `food-beverage.md` | dishes, drinks, kitchens, restaurants, food process shots |
| `real-estate.md` | rentals, listings, rooms, exteriors, amenities, Airbnb, hotels |
| `people-portrait.md` | headshots, interviews, lifestyle people, crowds, emotions |
| `events.md` | weddings, parties, conferences, concerts, religious & cultural events, sports days |
| `travel-places.md` | cities, landmarks, transport, nature landscapes, drone/aerial |
| `product-commerce.md` | packshots, unboxings, demos, UGC ads, retail |
| `fashion-beauty.md` | outfits, try-ons, makeup, hair, nails, skincare |
| `fitness-sports.md` | gym, yoga, running, team sports, combat, outdoor sports |
| `automotive.md` | cars, bikes, interiors, details, driving, workshops |
| `business-education.md` | office, corporate, podcasts, tutorials, screen recordings, classes |
| `nature-animals.md` | wildlife, pets, plants, weather, sky, water |
| `construction-industrial.md` | sites, trades, machinery, renovations, before/after |
| `general.md` | fallback buckets + how to coin new categories |

## Naming rules (for contributors and for Claude when coining new labels)

- Paths are `domain/category/subcategory`, max 4 levels, lowercase kebab-case, ASCII only.
- Name what a video editor would search for, not what a classifier would output
  (`food/burger/smash-patty-press`, not `food/object/round-meat`).
- Prefer the most specific existing node. Only coin a new node when ≥2 shots would share it,
  or when the client obviously cares (e.g. a menu item).
- Never put people's real names in paths unless the user gave them. Use `person-a`, `person-b`...
- When you coin a node, add it to `analysis/labels.json -> project.new_categories` so it can be
  upstreamed to these files in a pull request.
