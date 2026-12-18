# Lettering from the sidewalk onward

Use the supplied upright II Vorkurs Bold outlines for transcriptions, sung words and subsequent type. Keep the projection mark and the filming credit including its signature as separate drawings. The two image references have different jobs. The type sample guides the soft falloff around a readable shape. The skull guides the transition from dense masses through square checks to sparse points. Its palette is optional. The method below describes the local preview. Tune the values after actual playback.

## Build the print

1. Typeset at double size or higher, respecting the native proportions and open counters. Compose the full resting phrase first. Reserve each position so earlier words stay put.
2. On each word’s own plane, measure signed distance from its silhouette, positive inside. Average distance in square cells. At 1080p use a 5 px pitch for ordinary sung words and 6–8 px for large accents. The pavement uses 7 px cells on a 1360 × 412 decal before perspective projection.
3. Start the Bayer matrix with rows `0 2` and `3 1`. Expand twice by placing four copies of four times the matrix in quadrants with offsets 0, 2, 3 and 1 in reading order. Threshold with (rank + 0.5) / 64. Keep a small seeded perturbation fixed across frames. Never regenerate random grain on a hold.
4. Increase coverage toward the stem interior. Outside the contour, start near half coverage and decrease exponentially over roughly one to three cells. Use the contour normal against a chosen direction to bias the spread. Thin the farthest points. Preserve a connected central stroke. Change direction and density between words while holding the palette.
5. Reveal the core on the vocal onset. Open the edge for four frames at 60 fps and hold. Remove ink in threshold order on release. For a rapid run shorten the spread first. Keep the grid attached through every camera move. A faint offset color edge and a single light pass across the emphasis are optional. Remove the accent first if the voice loses focus.

## Apply it to the cut

- **Concrete.** Project both lines through the tracked slab transform and camera move. Supersample the projection, let local brightness and pits break the ink and check the apostrophe at playback size. The two onset sets in seconds are 14.69 / 15.08 / 15.49 / 15.78 and 16.79 / 17.16 / 17.64 / 17.94. Reverse the main spread direction on the repeat. Dissolve at 16.30–16.66 and 18.35–18.76.
- **Field.** Sample the lower strip of the last camera frame. Use its luminance and an irregular moving boundary to reveal clumps into both margins. Vary refraction, violet, green and amber with the three guitar pulses. Use a 4 px screen grid on the midtones as a visual lead into print. Maintain a dark pocket and watch for reflected edges.
- **Pickup.** Seed the first character from sparse squares during the moving dive at 21.60. Resolve by 22.13. Ease from a close view into the set line by 22.52. Keep the first complete word near 22.33. The leading character is the deliberate exception to the normal onset rule.
- **Call and reply.** Put a compact line above a much larger stress at 23.07. Between 23.39 and 24.12 let the view tilt and move down one composition. The lower stress briefly remains as a dim anchor while the answer starts near 23.53. Give the answer its own hierarchy, with accents around 23.71 and 24.46. Let the words hold their shape.
- **Reuse test.** In a quiet landscape keep the type family, grid and vocal timing. Reduce scale and spread. Test whether the shot alone can provide movement. Check recognition on the first viewing, stability in compression, spacing at distance and attention to the subject before carrying over the camera move.
