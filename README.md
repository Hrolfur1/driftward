# Driftward

An open-space trading and combat game for phones (iOS and Android) and desktop browsers. You fly a ship around the Tamsin system, trade goods between six stations, take pirate bounty and patrol missions, and buy bigger ships. Progress is saved to the player's Claude account.

- **Play it:** https://claude.ai/artifact/Qtub37NR7gg9mzJk5HvoAH (private until shared from the artifact's Share menu)
- **Source:** `driftward.html`, a single self-contained page with no build step. Fonts come from Google Fonts; everything else is inline.

## Run it locally

```bash
node tools/serve.js
```

Then open http://127.0.0.1:5175. Locally the game saves to the browser's localStorage only; saving to a Claude account works only in the published artifact.

## What is in the game

- **Flight:** drag anywhere to steer, the speed bar sets speed (top notch is Cruise), Shield blocks all hits for a few seconds, guns auto-aim at pirates, and Autopilot flies to the set course. Keyboard: A/D turn, W/S speed, X stop, Q shield, Space fire, G autopilot, E dock, M map.
- **World:** a star, five orbiting planets, an asteroid belt and six stations. Positions come from the wall clock, so they are the same on every device.
- **Graphics:** the star and planets are drawn per pixel as spinning spheres lit by the star, from procedural surface maps (oceans with sun glint, clouds, city lights, lava, craters, gas bands) built a few rows per frame at start-up. They sit on a deeper layer than the flight plane, so they move with parallax. Ships roll into turns, stations are tilted wheels, and rocks are pre-rendered tumbling sprites. If frames run slow, planet resolution steps down on its own.
- **Economy:** 8 goods. Each station makes some goods and demands others; trading moves prices, which recover over about five minutes. News events cause temporary shortages and surpluses.
- **Ships:** 7 ships sold at four shipyards, with trade-in, plus four outfitting upgrades that carry over between ships.
- **Missions:** bounties (a named ace and their wing at a marked position) and patrols (destroy N pirates), in four difficulty tiers.

## Saving

The artifact declares the `db` and `user` capabilities. Each player's save is one document at `data/users/<user id>/voyage`, private to that player. A copy is also kept in localStorage under `driftward-voyage-v2`. On load the game compares the two by `updatedAt` and keeps the newer one, and actions stay locked until that comparison finishes. `normalize()` sanitizes every save it loads, so new fields need a default there.
