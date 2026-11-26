# Driftward

An open-space trading and combat game for phones (iOS and Android) and desktop browsers. You fly a ship across four star systems joined by jump gates. You trade goods between 20 stations and landing ports, cross each system by hyperdrive, take pirate bounty and patrol missions, buy bigger ships, and refit and paint them. Progress is saved to the player's Claude account.

- **Play it:** https://claude.ai/artifact/Qtub37NR7gg9mzJk5HvoAH (private until shared from the artifact's Share menu)
- **Source:** `driftward.html`, a single self-contained page with no build step. Fonts come from Google Fonts; everything else is inline.

## Run it locally

```bash
node tools/serve.js
```

Then open http://127.0.0.1:5175. Locally the game saves to the browser's localStorage only; saving to a Claude account works only in the published artifact.

## What is in the game

- **Flight:**
  - Drag anywhere to steer. The speed bar sets speed, and its top notch is Cruise.
  - Shield blocks all hits for a few seconds. Guns auto-aim at pirates.
  - Autopilot flies to the set course.
  - Jump charges the hyperdrive and carries you most of the way to the course in seconds. Pirates within 2.5 Gm block it.
  - Keyboard: A/D turn, W/S speed, X stop, Q shield, Space fire, J jump, G autopilot, E dock, land or use a gate, M map.
- **Systems:** the systems are joined in a ring by jump gates, and each gate charges a toll.
  - **Tamsin:** the yellow home system.
  - **Calyx:** a red dwarf with mines and heavy shipyards.
  - **Vesper:** a blue star with high-tech worlds and the best fittings.
  - **Hollow:** a lawless violet dwarf with pirates everywhere, top prices and black-market warships.
  - Fly into a gate's ring and tap the gate button. You come out at the paired gate in the next system.
  - A course set for a station in another system leads to the next gate on the way, then carries on after you arrive.
  - The map has a Star chart view of all four systems and can show any system's map.
  - Only the system you are in is simulated. `setSystem()` swaps the `BODIES`, `STATIONS`, star, belt and edge globals, and `enterSystem()` frees the last system's surface maps and queues the new ones.
- **World:** each system has a star, two to five giant planets (600 to 3,000 world units across, against ships of 12 to 56), an asteroid belt with a mining camp, orbital stations and surface ports. Fly over a port's pad and tap Land; the docked screen then shows the planet's surface. Positions come from the wall clock, so they are the same on every device. Saves made before the first system grew carry a missing `ws`, and `normalize()` stretches their bounty markers out to the new scale.
- **Graphics:**
  - The star and planets are drawn per pixel as spinning spheres lit by the star. They come from procedural surface maps (oceans with sun glint, clouds, city lights, lava, craters, gas bands) built a few rows per frame.
  - Planets of one kind get their own colours (`pal`) and shapes (`seed`, which offsets the noise) in `BODY3D`.
  - Up close, the part of a planet in view is drawn in cached tiles near screen resolution, with smooth sampling and a fine detail pattern.
  - Planets sit on a deeper layer than the flight plane, so they move with parallax.
  - Ships are built from parts that match their role (cargo pods, turrets, wing guns, armour, radiators) and roll into turns.
  - Stations are tilted wheels, gates are lit rings, and rocks are pre-rendered tumbling sprites.
  - If frames run slow, planet resolution steps down on its own.
- **Economy:** 8 goods. Each station makes some goods and demands others; trading moves prices, which recover over about five minutes. News events from across the cluster cause temporary shortages and surpluses.
- **Ships:** 14 ships, each sold at the yards of particular systems, with trade-in. Some have a perk:
  - mining: rocks break faster and drop more ore;
  - stealth: fewer pirates find you;
  - swift: a faster cruise.
- **Refits:**
  - There are four refits. Each level costs more than the one before.
  - Each level past the first also uses goods from the hold: Electronics, Fuel cells or Alloys.
  - A shipyard's `grade` caps the level it can fit. Tamsin's yards reach 3 or 4, and Blackdock in Hollow reaches 8.
  - Each hull has a number of refit `slots`. Buying a smaller ship strips the levels that don't fit.
- **Hangar:**
  - Any station repaints your ship: hull colour, trim, markings, engine glow and canopy.
  - You can name your ship.
  - Shipyards sell fittings: one gun type (pulse, scatter, lance, storm) and one module (tractor beam, scanner, shield capacitor, afterburner, repair nanites). Each is bought once and swapped for free.
- **Missions:**
  - Bounties: a named ace and their wing at a marked position in the giver's system.
  - Patrols: destroy N pirates.
  - Both come in four difficulty tiers and pay more in the outer systems.
  - When a mission is done, the rest of the wing breaks off. Pirates show up far less often for two minutes (`CALM_S`).

## Saving

The artifact declares the `db` and `user` capabilities. Each player's save is one document at `data/users/<user id>/voyage`, private to that player. A copy is also kept in localStorage under `driftward-voyage-v2`. On load the game compares the two by `updatedAt` and keeps the newer one, and actions stay locked until that comparison finishes. `normalize()` sanitizes every save it loads, so new fields need a default there.

- `save.at` is the last station docked at. Its system is the system you load into.
- Bounty missions carry a `sys`; older saves default to their giver's system.
- `look`, `gear` and `owned` hold the paint job, fitted gun and module, and fittings bought.
