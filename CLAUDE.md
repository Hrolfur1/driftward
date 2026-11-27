# DRIFTER

This folder holds Driftward, a single-file browser game published as a Claude artifact. Read README.md first.

- The published game is https://claude.ai/artifact/Qtub37NR7gg9mzJk5HvoAH. To update it, read that artifact first, then publish `driftward.html` to the same `url`, so players keep the link and their saves. Leave `capabilities` out of the publish so the stored `db` and `user` declaration carries over.
- Players' saves live in the artifact's database at `data/users/<id>/voyage` and in localStorage. Never rename that path or the `driftward-voyage-v2` key, and give every new save field a default in `freshSave()` and a check in `normalize()`, or existing players lose progress.
- The installable app is a copy in `docs/` that GitHub Pages serves at https://hrolfur1.github.io/driftward/ (public repo Hrolfur1/driftward). After changing `driftward.html`, run `node tools/build-app.js` and commit `docs/` with it; push only when the user asks. Never edit `docs/index.html` by hand.
- The page is plain HTML, CSS and JS with no build step. Keep it one file. The artifact's CSP only allows scripts from cdnjs, jsDelivr, unpkg and similar CDNs and stylesheets from Google Fonts.
- Test at phone size (375×812) with `node tools/serve.js` and the in-app browser before publishing. The in-app browser runs the game slower when its pane is hidden, so judge speed and feel on a real phone.
- The script is split into sections marked `// ===...=== name` (world data, save data, market and news, missions, sound, positions, flight state, drawing, HUD, station screens, system map, input, loop). Keep new code in the matching section.
