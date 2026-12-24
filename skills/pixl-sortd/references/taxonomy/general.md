# Fallback & how to coin new categories

If none of the domain files fit, start with these buckets and coin specific sub-nodes under them:

- `general/people/` people doing things, not otherwise classified
- `general/places/indoor/` and `general/places/outdoor/`
- `general/objects/` things, products, details
- `general/text-signage/` signs, documents, screens with text
- `general/vehicles/`
- `general/animals/`
- `general/abstract/` textures, light leaks, bokeh, out-of-focus, motion blur art
- `general/screens/` phone/computer/TV content
- `general/documents/` receipts, IDs, contracts (flag `sensitive` in tags, never upload anywhere)

## Coining a node

1. Identify the *domain* the client is in (what they'd pay an editor to cut). Create `domain/` if new.
2. Group by *what the editor will search for*: the subject first, then the action.
3. Keep siblings at the same level of specificity (`burger/`, `pizza/`, not `burger/`, `food-items/`).
4. Record every coined node in `labels.json -> project.new_categories` with a one-line definition.
   Contributors upstream those into a new `<domain>.md` file here.
