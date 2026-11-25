# Driftward

An open-space trading and combat game for phones (iOS and Android) and desktop browsers. You fly a ship around the Tamsin system, trade goods between six stations and four landing ports, jump across the system by hyperdrive, take pirate bounty and patrol missions, and buy bigger ships. Progress is saved to the player's Claude account.

- **Play it:** https://claude.ai/artifact/Qtub37NR7gg9mzJk5HvoAH (private until shared from the artifact's Share menu)
- **Source:** `driftward.html`, a single self-contained page with no build step. Fonts come from Google Fonts; everything else is inline.

## Run it locally

```bash
node tools/serve.js
```

Then open http://127.0.0.1:5175. Locally the game saves to the browser's localStorage only; saving to a Claude account works only in the published artifact.

## What is in the game

- **Flight:** drag anywhere to steer, the speed bar sets speed (top notch is Cruise), Shield blocks all hits for a few seconds, guns auto-aim at pirates, Autopilot flies to the set course, and Jump charges the hyperdrive and carries you most of the way to the course in seconds (pirates within 2.5 Gm block it). Keyboard: A/D turn, W/S speed, X stop, Q shield, Space fire, J jump, G autopilot, E dock or land, M map.
- **World:** a star, five giant planets (600 to 3,000 world units across, against ships of 12 to 48), an asteroid belt, six orbital stations and four surface ports, spread over about 80 Gm. Fly over a port's pad on Ember, Verdance, Meridian or Cold Reach and tap Land; the docked screen then shows the planet's surface. Positions come from the wall clock, so they are the same on every device. Saves made before the system grew carry a missing `ws`, and `normalize()` stretches their bounty markers out to the new scale.
- **Graphics:** the star and planets are drawn per pixel as spinning spheres lit by the star, from procedural surface maps (oceans with sun glint, clouds, city lights, lava, craters, gas bands) built a few rows per frame at start-up. Up close, the part of a planet in view is drawn in cached tiles near screen resolution, with smooth sampling and a fine detail pattern. They sit on a deeper layer than the flight plane, so they move with parallax. Ships are built from parts that match their role (cargo pods, turrets, wing guns, armour, radiators) and roll into turns, stations are tilted wheels, and rocks are pre-rendered tumbling sprites. If frames run slow, planet resolution steps down on its own.
- **Economy:** 8 goods. Each station makes some goods and demands others; trading moves prices, which recover over about five minutes. News events cause temporary shortages and surpluses.
- **Ships:** 7 ships sold at four shipyards, with trade-in, plus four outfitting upgrades that carry over between ships.
- **Missions:** bounties (a named ace and their wing at a marked position) and patrols (destroy N pirates), in four difficulty tiers.

## Saving

The artifact declares the `db` and `user` capabilities. Each player's save is one document at `data/users/<user id>/voyage`, private to that player. A copy is also kept in localStorage under `driftward-voyage-v2`. On load the game compares the two by `updatedAt` and keeps the newer one, and actions stay locked until that comparison finishes. `normalize()` sanitizes every save it loads, so new fields need a default there.
