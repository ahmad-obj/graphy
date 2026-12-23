# Revision scope and preview costs

Run `./studio scope OLD.json NEW.json` on sibling versions. It returns one-based inclusive shot ranges and shell commands for reviewing the edits plus one neighboring shot on either side. An earlier timing change includes the remaining timeline. Sound moves include both old and new spans. Unknown audio duration extends to the end. Global setting changes and captioned edits trigger whole-cut review. If more_ranges is positive, inspect the full timeline. This comparison reads JSON only. It cannot see files edited in place, determine creative impact or verify media rights.

Example using sibling edit snapshots:

```sh
./studio scope projects/my-reel/v1.json projects/my-reel/v2.json
```

The second shot changed. Inspect the join with both shots. For another check of the unchanged opening alone, preview shots 1 through 1. Uncaptioned previews can reuse a verified version when selected shot settings, asset stamps, render setup, timeline position and relevant sound agree. The new sibling receives the current complete timeline. Original previews stay separate. Use GRAPHY_NO_REUSE=1 to bypass draft reuse. Shot intermediates may still be reused. Run preflight on the full edit even when a regional preview works.

## Genre coverage

[Seven public leads](../library/genre-leads.tsv) fill route inspection examples across `library/routes.tsv` (24 profiles). Verify actual footage and timing before citing a technique; links grant no reuse rights.
