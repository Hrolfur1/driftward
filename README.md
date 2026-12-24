# Driftward

An open-space trading, mining, exploration and combat game for phones (iOS and Android) and desktop browsers. You fly a ship across forty star systems joined by jump gates, and find six more beyond hidden rifts. You trade between stations, mine rare ores, scan signals, take contracts for four guilds, climb their ranks, buy bigger ships, and refit and paint them. Progress is saved to the player's Claude account.

- **Play it:** https://claude.ai/artifact/Qtub37NR7gg9mzJk5HvoAH (private until shared from the artifact's Share menu)
- **Install it as an app:** https://hrolfur1.github.io/driftward/ (public; see below)
- **Source:** `driftward.html`, a single self-contained page with no build step. Fonts come from Google Fonts; everything else is inline.

## Install it on a phone

The installable version is built into `docs/` and served by GitHub Pages. It runs full screen from its own home-screen icon and works offline once it has loaded.

- **iPhone:** open https://hrolfur1.github.io/driftward/ in Safari, tap Share, then Add to Home Screen.
- **Android:** open it in Chrome, open the menu, then tap Install app (or Add to Home screen).

On iPhone the game keeps its HUD and controls clear of the notch and the home bar, starts sound on the first tap, and blocks page zoom and the long-press callout. Safari on iPhone has no full screen, so in the Safari tab the pause menu's Full screen button explains Add to Home Screen instead. The ring/silent switch mutes the game's sound, as it does for other web games.

The app saves to the phone only, not to a Claude account. On iPhone the home-screen app also keeps a separate save from the Safari tab. To move progress between the Claude version and the app, use Export save and Import save at the bottom of any station's Services tab.

To update the app after changing `driftward.html`, run `node tools/build-app.js`, then commit and push. `node tools/make-icons.js` redraws the icons. Locally, `node tools/serve.js` serves the build at http://127.0.0.1:5175/app/.

### Test copies

A branch can be tried on a phone without changing the main app. A test copy lives in its own folder under `docs/`, with its own home-screen name, service worker and offline cache, and the main app's service worker leaves that folder alone. It shares the save with the main app in the same browser, because both are on the same site.

- **iPhone test:** https://hrolfur1.github.io/driftward/iphone/ runs the `iphone` branch (notch and home-bar spacing, sound on first tap, no page zoom).

To rebuild it from its branch, then rebuild the main app so its service worker knows about the folder:

```
git show iphone:driftward.html > ../iphone.html
node tools/build-app.js --test iphone --label iPhone --src ../iphone.html
node tools/build-app.js
```

To remove a test copy, delete its folder and run `node tools/build-app.js` again.

## Run it locally

```bash
node tools/serve.js
```

Then open http://127.0.0.1:5175. Locally the game saves to the browser's localStorage only; saving to a Claude account works only in the published artifact.

## What is in the game

- **Rarity and materials:** every good has a rarity, from Common through Uncommon, Rare and Epic to Legendary (`RARITY`, `tier` on each good). Eleven materials are found only, never sold by a station (`rare: true`): salvage scrap, titanium, cobalt, helium-3, platinum, iridium, weapon cores, star crystals, Precursor relics, void matter and neutronium.
  - Each belt carries one trace mineral in its common rocks (`trace` on each system: helium-3 around blue and violet stars, cobalt around deep-red ones, titanium elsewhere), which any ship can mine. Dense rocks sometimes give iridium instead of platinum, and void rocks now and then a neutronium shard.
  - Pirate wrecks shed scrap, warships may leave weapon cores, and warlords carry the rarest stock. Derelicts hold Precursor relics, most often beyond the rifts.
  - Which stations pay well for each material follows from what they already make and buy (`FOUND_WANT`). Shortages can hit materials too, and mining contracts ask for the giver’s belt mineral, iridium and neutronium.
  - Rare finds glow in their rarity’s colour in flight and chime when scooped. The first of each material counts toward Materials found in the Captain’s log.
- **Background music:** a quiet retro synth loop in A minor (pad, bass, an echoing arpeggio), made live with Web Audio, so there is no audio file. Drums join only in flight. It starts on the first tap and stops while the page is hidden.
- **Settings:** opened from the pause menu or the Services tab. Game sound (mutes everything), Music on/off, music and effects volume sliders, Reduce motion (starts from the device's own setting), 3D graphics (on by default, greyed out where WebGL or three.js can't load) and Vibration (hidden where the browser can't vibrate).
- **3D graphics:** in flight, ships, stations, gates and asteroids are lit 3D models drawn with three.js (loaded from jsDelivr) on a WebGL canvas between the sky canvas and the flight canvas. The camera (a 40° lens) hangs straight above the flight plane at the height where the plane shows at the 2D zoom, so things away from the centre of the screen show their sides, so positions, hit circles, labels and the HUD all line up with the 2D game. Every hull in `SHIPS` and `PIRATE_MODELS` has a model built in Blender (see Ship models below): its 2D painting is baked once into a texture and laid over the model from above, without the painting's own 2D shading (the 3D light does that), raised to 1.5 times their modelled height, with baked ambient occlusion, glass canopies, glowing nozzles and turrets that turn to aim. Models carry six materials: the painted hull, glass, glow, bare metal, lit windows and solar panels. Hull, metal and station surfaces carry a panel normal map and a grime roughness map drawn in code at start, box-projected so every side shows plating and rivets at a scale set by the hull's size. Small hulls (under 17) are built with less fine detail, because they are a few pixels on screen. A hull without a model (any outline not in those lists) gets an extruded hull, wings and side hulls with a cut-out card for the other parts. Ships roll into turns and are lit from the star. Big hulls (size 30 and up) stow for a jump: while the drive charges, their wings and radiators swing up against the hull, solar sails and masts draw in, dishes tip down, gun barrels and drills run back and turrets sink, one after another; they stay stowed through hyperspace or a gate and put everything out again on arrival (`F.dep`, and `n.dep` for AI ships near a gate, 1 out, 0 stowed; `stow3D` moves the parts). Lighting is a hard sun with little ambient, ACES tone mapping, an environment map of black sky with the star's glare and a faint galactic band (turned each frame to the star) for reflections in metal and glass, and soft shadows that stations and gates throw on themselves. Stations are one of four Blender designs (`station-wheel`, `station-twin`, `station-spire`, `station-works`; `STATION_KIND3D` picks one from what a station makes and a hash of its id), tilted, with the wheels spinning, solar arrays swung to the station's own angle, lit windows, and docking lights in the station's accent colour. Gates are a Blender model of 24 segments with emitters glowing in the colour of the system they lead to, clamps and four lit pylons. Rocks are instanced smooth rocks with craters, with a pitted normal map. Outposts are still 2D. Big things draw first and ships after, so a ship is never hidden inside a station. Engine plumes, nav lights, trails, shots and glows stay 2D on top. The planets, the star and the docked view stay 2D. If three.js fails to load, the GL context is lost or a 3D frame throws, the game falls back to the full 2D renderer; if frames stay slow for four seconds the GL layer drops to one pixel per CSS pixel.
- **First-voyage guide:** a new captain gets a step-by-step guide through one trade run and a first contract: buy a cargo, set a course, launch, fly there, dock, sell, and take a contract.
  - Each step shows as a card on the station sheet and as a strip under the course line in flight, and the control to use next pulses. A step moves on as soon as the player has done it, however they got there (`tutCheck()` runs every frame).
  - The suggested run is a good made at the current station that another station in the same system wants, preferring stations whose contract board starts below Hard. The contract step points at the easiest contract on the board, or sends the player back to a station with easier work.
  - Finishing pays a one-time starter grant of 750 credits (`TUT_GRANT`). The card's Skip the guide link ends it early, and Replay the guide on the Services tab starts it again (without a second grant).
- **Flight:**
  - Drag anywhere to steer. The speed bar sets speed, and its top notch is Cruise.
  - Shield soaks up hits for a few seconds, up to a pool (`shieldCap()`, shown on the button). Hit harder than that and it breaks, and recharges `SHIELD_BREAK_CD` seconds slower. Guns auto-aim at pirates, and hit `CLEAN_K` harder with the nose within `CLEAN_AIM` of the target.
  - Autopilot flies to the set course.
  - Jump charges the hyperdrive and carries you most of the way to the course in seconds. Pirates within 2.5 Gm block it.
  - Keyboard: A/D turn, W/S speed, X stop, Q shield, Space fire, J jump, G autopilot, E dock, land or use a gate, M map.
  - Pinch two fingers together in flight to zoom out (on a desktop, scroll down), as far as `ZOOM_OUT` (four times the default view across). Reaching it never opens the map: a new pinch that starts at the widest zoom (`pinch.atMax`) and goes on to `PINCH_OPEN` of it does, as does a new scroll after a pause of `WHEEL_GAP` ms. The map closes the same way: in your own system, once it is zoomed all the way in, a new pinch or scroll in with your ship on screen goes back to flying at the widest zoom (`mapBackToShip()`).
  - The camera frames the ship by its size (`sizeZoom()`): bigger ships fly further out. Spreading two fingers (or scrolling up) zooms in, up to `zoomInMax()`, and the zoom (`zoomUser`) stays until you pinch again.
- **Systems:** the systems are joined by jump gates, and each gate charges a toll.
  - **Tamsin:** the yellow home system.
  - **Calyx:** a red dwarf with mines and heavy shipyards.
  - **Vesper:** a blue star with high-tech worlds and the best fittings.
  - **Hollow:** a lawless violet dwarf with pirates everywhere, top prices and black-market warships.
  - **Aurum:** the capital, eight stations around a golden star. Crown Station's admiralty yards sell every warship up to the Monarch.
  - **Cassia:** a wealthy blue-white system of garden worlds and island resorts.
  - **Marrow:** an orange mining system between Calyx and Aurum.
  - **Tarn** and **Scour:** frontier systems past Cassia.
  - **Carrion:** the pirate stronghold beyond Hollow, with one black market.
  - **The outer reaches:** 30 more systems around the core, in four regions: west past Tamsin (Linden to Thorn and Mistral), north past Calyx and Marrow (Quill to Hex), east past Carrion and Tarn (Rook to Zenith), and south past Vesper and Scour (Coral to Obsidian). Each region mixes all four security levels, safest near the core.
    - They are written as short specs in `EXT` (name, security, chart position, star colours, about, worlds and stations) and built when the page loads. Each world borrows the look of a core world of its kind (`EXT_WORLDS`) with its own shape; only worlds with port scenery (`EXT_PORTS`) carry landing ports. Each station type in `EXT_KIND` sets what it trades, its description and its station layout. Edge, belt, danger, toll, pay and ores follow from security and distance from the core.
    - `EXT_LINKS` lists their gates. Each gate faces the system it leads to (`free()` turns it aside from another gate). `hops()` counts jumps by breadth-first search.
- **Security:** each system has a level (`sec`, described in `SEC`). The busiest systems are the safest.
  - High (Tamsin, Aurum, Cassia): no pirates but bounty targets. Militia patrol ships (`law`) fly between stations.
  - Medium (Calyx, Vesper, Marrow): pirate packs (`packs`) roam between waypoints and show on the radar and the system map. Within reach they attack; a broken pack is replaced elsewhere after 75 seconds.
  - Low (Tarn, Scour, Halcyon, Ashfall, Thalassa): pirates turn up anywhere away from stations and gates.
  - Unsafe (Hollow, Carrion, Gloam, Nadir, Verge): pirates turn up often, in groups, with gunships, frigates and carriers, and packs roam as well.
  - `zoneDz()` gives pirate strength at a point; `dangerAt()` is the same where random pirates appear, and 0 elsewhere.
  - Fights are mostly one on one. Each level's `sizes` gives the odds of meeting 1 to 5 pirates at once (`groupSize()`): five happens only in unsafe space, about one time in 25. A new random group turns up only once the last one is gone or has fled.
- **AI pilots (`pilots`):** other captains live in every system, so it feels busy. `PILOT_MIX` sets how many of each role a security level holds, and `PILOT_HULLS` which ships they fly. They are not saved: `resetPilots()` builds a fresh crowd on arrival.
  - Traders haul between stations or leave by a gate. Each carries the good that pays best on its route (`pickCargo()`), and its radio chatter names the real price where it is going.
  - Miners fly to the belt, cut rock for a while (a beam and sparks) and take the load home. Couriers run between stations and gates at speed.
  - Bounty hunters chase pirate packs: out of your sight they skirmish, and either the pack breaks up or the hunter is lost. Near you they join your fights; pirates shoot back at them, and a pirate a hunter finishes off pays you half its bounty (`p.npcHit`).
  - In low security and worse, pirate pilots hunt traders and miners away from stations. The victim calls a mayday and runs for a station; killed, it leaves its cargo adrift. Fly close and the pirate turns into a real one that attacks you; kill it and the trader you saved tips you.
  - Pilots fly at your speed near you and cruise far faster out of sight. Every 18 seconds, if fewer than two are within 9,000 units, a far one is moved onto your way, out of view. They show on the radar and the system map in their role's colour, with a name tag when you are close. Radio chatter comes every 40 to 75 seconds when no pirates are about, and a pilot you pass close by says hello.
- **Pirates:** `PIRATE_KIND` holds raiders, gunships (twin guns, about three times the hull), frigates (turrets that fire in any direction), carriers (turrets, and up to two fighters out at once) and fighters. Heavy ships drop more cargo and pay larger bounties.
  - Interceptors are fast darts that fly through you instead of circling (`dart`). Bombers fire slow homing torpedoes (`torp`, 3 damage) that your guns can shoot down. Marauders are heavy brawlers with a fan of three guns (`spread`). Stalkers stay cloaked (`cloak`, `p.vis`) until you are within 480 units, they fire or they are hit; cloaked ships are left off the radar, edge arrows, auto-aim, turrets and fighters.
  - **Fighting them:** each pirate's bolts do its kind's `dmg`, times the danger where it was met (`pirateDmg()`: up to 2.5 times at the most dangerous, and 35% more per depth). Bounties are `BOUNTY_K` higher to make up for smaller groups.
    - `heavy` hulls (gunships, frigates, marauders, stalkers and bounty aces) stop now and then to charge a heavy shot: a glow at the nose and a red sight line for `HEAVY_CHARGE` seconds, then one slow slug at `HEAVY_MULT` times their damage. Shield it, slip aside, or break the charge with a missile or `HEAVY_BREAK` of its hull in fire.
    - `armor` (gunships, frigates, carriers, marauders): energy bolts lose that share of their damage, kinetic rounds half of it, and armour-piercing rounds and missiles none. Their hull bar is brass.
    - `shield` (interceptors, bombers, stalkers): an energy screen worth that share of the hull, shown as a blue bar. Energy bolts strip it at 1.5 times, rounds at 0.55 times, missiles at full. It comes back after `PSH_DELAY` seconds without a hit.
    - `harmPirate()` applies all of this to every hit, and `threatLabel()` rates a group against your ship as Easy, Even, Hard or Deadly in the contact toast.
  - Each security level's `mix` sets how often wingmen are interceptors, bombers or stalkers, and how often a raider lead is a marauder (`groupKinds()`). High security has none.
  - Bosses (`boss: true`) are met only through warlord hunts and adventures: the Dreadmaw (pirate dreadnought, 140 units), Basilisk (lance cruiser, 110), Hydra (supercarrier, 210) and Red Throne (flagship, 270). Their hull comes from `bossHp()`, and shots hit anywhere on the long hull (`hitsPirate()`, an ellipse); the hull is solid and shoves you aside.
  - At two thirds and one third of its hull (`BOSS_PHASES`) a boss raises a shield for `BOSS_SHIELD_S` seconds, fires faster and calls the escorts listed in its `escorts`. A `beam` boss charges a lance (a red line for `BEAM_CHARGE` seconds that swings slowly after you), then fires it for `BEAM_FIRE` seconds. Bosses keep their distance and turn broadside. A boss dies in a string of blasts (`blasts`) and drops rare ores.
  - The nearest boss's name and hull show in a bar low on the screen (`drawBossBar()`), and the camera pulls back when one is within reach.
  - Fly into a gate's ring and tap the gate button. You come out at the paired gate in the next system.
  - A course set for a station in another system leads to the next gate on the way, then carries on after you arrive.
  - The map has a Star chart view of every known system and can show any system's map. The chart shows each system as a small star with its name and security level. Where labels would overlap, a label drops its security line, then hides until you zoom in.
    - Your own system's map opens zoomed in on your ship (`mapHome()`), with a quick zoom-out. Drag to pan, pinch or scroll to zoom, and tap to select. The target button re-centres on you.
    - `mapZ` is the zoom over the scale that fits the whole system, and (`mapCX`, `mapCY`) is the world point at the centre.
    - Pinching out past the whole system switches to the star chart, which opens zoomed in on that system (`chartHome()`). Drag to pan and pinch or scroll to zoom out to all of known space (`chartZ`, `chartCX`, `chartCY`). Spreading past the closest zoom opens the system between your fingers.
  - Only the system you are in is simulated. `setSystem()` swaps the `BODIES`, `STATIONS`, star, belt and edge globals, and `enterSystem()` frees the last system's surface maps and queues the new ones.
- **World:** each system has a star, two to five giant planets (600 to 3,000 world units across, against ships of 12 to 56), an asteroid belt with a mining camp, orbital stations and surface ports. Fly over a port's pad and tap Land; the docked screen then shows the planet's surface. Positions come from the wall clock, so they are the same on every device. Saves made before the first system grew carry a missing `ws`, and `normalize()` stretches their bounty markers out to the new scale.
- **Graphics:**
  - The star and planets are drawn per pixel as spinning spheres lit by the star. They come from procedural surface maps (oceans with sun glint, clouds, city lights, lava, craters, gas bands) built a few rows per frame.
  - Planets of one kind get their own colours (`pal`) and shapes (`seed`, which offsets the noise) in `BODY3D`.
  - Up close, the part of a planet in view is drawn in cached tiles near screen resolution, with smooth sampling and a fine detail pattern.
  - Planets sit on a deeper layer than the flight plane, so they move with parallax.
  - The look aims for realism rather than arcade neon. Light comes from the star everywhere: lit sides are bright and far sides close to black, since space has no fill light. Planets get a warm band at the terminator.
  - Ships are built from parts that match their role (cargo pods, turrets, wing guns, armour, radiators, drills, dishes) and roll into turns.
    - Hulls are drawn as paint under a tile of weathered plating (`plating()`: panels, streaks and grit), with the markings on top. Light is the colour of the local star (`starLight()`). Each hull is shaded as a rounded body: the flank toward the star is lit, the far flank falls into deep shadow, and a glint runs along the ridge. It has soot behind the engines, a dark band where it meets the wings, a soft sheen and a small hot spot from the star, and lit windows on big hulls.
    - Exhaust is a white-hot core inside a thin translucent plume with shock diamonds, and nozzles glow dull red even at rest. Attitude jets puff at the bow in hard turns.
  - Stations are tilted wheels of grey metal with dark solar arrays, drawn `STATION_SCALE` times their sketch size so the wheel is about as long as the biggest carrier; they orbit `60 * STATION_SCALE` units higher to clear the cloud tops. Gates are metal rings with a faint field, drawn `GATE_SCALE` times their sketch size (rifts too) so the biggest carrier fits through; you use one within `GATE_R` of its centre and come out `GATE_OUT` from the far one. Rocks are pre-rendered tumbling sprites, and ore rocks show mineral glints that flash as they turn.
  - Weapons fire short white-hot bolts. Explosions are a flash, a brief fireball, sparks that streak along their flight, and billowing smoke (`puffSprite()`) lit on the star side. Destroyed ships throw tumbling hull plates (`debris`) that glow red at the torn corner and cool; broken rocks throw lit chips.
  - The sky (`buildSky()`) is one tileable picture: a winding galactic band with dust lanes and thousands of faint stars coloured by temperature. Steady foreground stars sit over it, and the star adds a camera bloom (`drawBloom()`) when it is near the view.
  - The HUD uses a muted, near-black palette with thin rules and no glows.
  - The picture above the docked sheet (`drawPortView()`) is a painted scene, built once per port, screen size, time of day and weather, a few steps per frame.
    - Landing ports (`buildCity()`) show a skyscraper city under the planet's sky, with the ship on a raised pad. The city has three ranks of towers fading into the haze, low-rise blocks, lit windows, warning lights and neon. Air traffic crosses it, and searchlights sweep at night.
    - Orbital stations (`buildOrbital()`) show the station over the planet's limb, with your ship at its docking pier, other ships at berth and shuttles passing. Belt stations show rocks instead of a planet.
      - Each station has its own layout (`STATION_LAYOUT`, drawn by `LAYOUTS`): a great ring and spine, a wheel seen at an angle, a spire of stacked decks on a tether, an industrial yard with a glowing smelter, a captured asteroid being mined, or a frontier cluster of mismatched modules.
      - About half the stations are mirrored, so their sun and pier sit on the left.
    - `portMood()` sets the time of day and the weather from the wall clock, offset per port. A day lasts 48 minutes and the weather turns every 12.
      - Planets draw their weather from `SURF_WX`: rain, thunderstorms, fog, overcast, ice flurries, dust storms, ash fall or volcanic haze.
      - Stations draw from `ORBIT_WX`: aurora, meteor showers or solar storms. At night a station is in the planet's shadow, and the planet shows city lights.
    - A chip at the top of the view names the time and weather.
  - If frames run slow, planet resolution steps down on its own.
- **Deep systems:** Halcyon, Ashfall, Thalassa, Gloam, Nadir and Verge (`deep` 1 to 3 in `SYSTEMS`).
  - Each lies beyond a rift at the edge of the system in its `from` field. Rifts are gates with `rift: true` and no toll.
  - A rift shows once its system is found (`save.found`): scan the nav beacon signal in the system it opens from.
  - Crossing an uncharted rift needs a survey drive (`scan`) of at least the system's depth.
  - Scanning every signal in a deep system charts it (`save.charted`). Its outpost station (`outpost: true`) then opens, and any ship can cross the rift.
  - `gateKnown()`, `stationOpen()` and `sysKnown()` decide what shows. `setSystem()` filters `STATIONS` and `SYS_GATES` by them (`raw` skips this before the save loads).
- **Signals:** `SIGNALS` holds 3 per charted system and 4 per deep system, with fixed positions. Only a ship with a survey drive sees them, on the radar, the map and in flight.
  - Slow down within `SCAN_R` and the scanner sweeps the signal in `SCAN_TIME` seconds.
  - Each scan adds survey data (`save.data`), sold automatically at the next station you dock at. It is lost if you are towed.
  - Derelict signals also drop salvage.
- **Mining:** belt asteroids come in four classes (`cls`), with each system's mix in `ores`.
  - Common rocks give ore and water.
  - Dense rocks give platinum and need a grade 1 mining rig. Core rocks give star crystals and need grade 2. Void rocks, found in depth 2 and 3 systems and a few in the unsafe outer systems, give void matter and need grade 3.
  - A rig is the ship's `rig` field. Shots without a high enough rig only spark off the rock.
  - Platinum, star crystals and void matter are `rare` goods: no station sells them, and some stations pay a premium for them.
- **Guilds:** the Traders' Guild, Militia, Miners' Union and Survey Corps each give a rank from 0 to 10 (`GUILD_XP` thresholds).
  - Experience comes from profitable sales, pirate kills, mined rocks, scanned signals, charted systems and contracts.
  - Big ships need ranks to buy (`req`). Saves made before guilds existed are seeded from their stats in `normalize()`.
- **Economy:** 10 trade goods and 11 found materials (see Rarity and materials). Each station makes some goods and demands others. Each unit traded moves the price by `PRESS` (0.05%), so a 1,000-unit load moves it about 50% and big hauls still pay; prices recover over about five minutes (`FADE_S`). News events from across the cluster cause temporary shortages and surpluses.
  - Hull plates and machine parts are made goods: plates where alloys are made and parts where electronics are made. Shipyards buy plates; mining and fuel stations and the biggest ports buy parts.
  - Supply chains (`CHAIN`): each made good has inputs (alloys from ore and fuel cells, plates from alloys, parts from alloys and electronics, and so on). Buying a good where it is made pushes its inputs' price up there, and selling an input lowers the output's price. A shortage of an input raises the output's price at its makers by 22%; a glut lowers it by 14%.
  - Market cycles (`cycle()`): every trade good's price drifts with two slow waves, up to about ±20%, the same at every station. The News tab's "Market cycles across the cluster" card shows each good's level and whether it is rising, steady or falling, with a reason (`CYCLE_WHY`).
- **Outposts:** a captain can run up to 10 outposts (`MAX_OUTPOSTS`) that produce goods while they are away. Each planet or moon, each asteroid belt and each star's corona has one outpost site (`SITES`, 214 in all: `w.<body>`, `b.<system>`, `s.<system>`). Sites show as hollow hexes on the system map and as beacons in flight; fly to one and tap Claim site.
  - Founding costs 15,000 credits, 15 alloys and 5 electronics (`OP_FOUND`), taken from the hold. An outpost has 3 structure slots, 300 storage and 2 power of its own. Expanding gives 5 and then 7 slots with 700 and 1,200 storage (`OP_UPGRADE`: plates, parts and, for the last, titanium).
  - Structures (`STRUCT`) depend on the site. Planets by kind (lava, desert, ice, ocean, garden, swamp, gas): mining rigs, ice drills, farm domes, gas skimmers (fuel and helium-3), geothermal plants (+6 power) and bio labs. Belts: mining rigs with the belt's trace mineral, ice drills and deep-core drills (platinum, iridium, crystals; void matter and neutronium in deep belts). Stars: solar harvesters (power from the star's size and heat, `starPower()`, 3 to 12, plus fuel cells) and crystal forges. Anywhere: smelter, plate press, parts fabricator, arms works (weapon cores) and storage depot (+400). Building costs credits plus materials from the outpost's storage first, then the hold; dismantling refunds half the credits.
  - Power is shared by every outpost you own in a system (`gridOf()`). When structures draw more than the grid gives, they all slow by the same share. Food in storage feeds the crews (4 units an hour, `OP_RATIONS`) for a 20% boost.
  - Production is worked out when you look (`settle()`): in quarter-hour steps, at most a week at a time, limited by inputs in storage and by free storage. Dock at the outpost to load and unload goods. The logbook's Assets tab lists outposts with Set course.
- **Storage:** the Market tab's "Storage here" card stores goods at any station and takes them back into the hold. It is free and unlimited, and the average price paid travels with the goods.
- **Logbook:** the book button in flight (or L), and Log on the docked screen, open the logbook from anywhere: contracts with a Set course button, the captain's rank and guild ranks with stats, and assets (credits, net worth, the ship you fly and its hold, stored ships, and goods stored at each station, each with Set course). It pauses flight like the map.
- **Ships:** 42 ships, each sold at the yards of particular systems, with trade-in. The biggest are sold only at the deep outposts and Crown Station.
  - Each hull is drawn from parts in `SHIPS` (`drawShip()`). Besides the hull, wings, pods and guns, a hull can have extra hull pieces (`hulls`: booms, outriggers, sponsons, the Bastion's hammerhead bow), `spars`, an open `truss`, a container `ring`, solar `sails`, flight `decks` with running lights, lit `hangars`, a spinning `cutter`, antenna `masts`, and a mining `head`.
  - Carriers are the biggest hulls: Hive 104 units, Citadel 150, Monarch 210 (a twin-deck carrier, bigger than the 160-unit Titan). Their fighters launch off the bow end of a flight deck. The pirate carrier is 92.
  - Hull traits:
  - perk mining: rocks break faster and drop more;
  - perk stealth: fewer pirates find you;
  - perk swift: a faster cruise;
  - `rig`: the mining rig grade (Prospector, Burrow, Ox and Sovereign 1, Dredger and Quarry 2, Colossus 3). A mining head can raise it by one, to 3 at most;
  - `scan`: the survey drive grade (Pathfinder and Lantern 1, Horizon 2, Odyssey 3);
  - `tur`: turrets that track the nearest pirate and fire on their own in any direction (`updateTurrets()`). Sentry, Tortoise and Quarry 1, Warden 2, Paladin and Trident 3, Aegis 4, Hive 2, Citadel 4, Monarch 6; Regent 2, Bastion 3, Dreadnought and Sovereign 4;
  - `mounts`: turret mounts the hull takes as a refit. Only the Titan has them (6); only fitted mounts are drawn. The Titan is the biggest hauler at 160 units long, with a 1,400-unit hold;
  - `bays`: fighters in the hangar (Hive 3, Citadel 5, Monarch 8). They launch when pirates are near and return when it is clear (`updateWing()`). A lost fighter is rebuilt every `WING_REBUILD` seconds in flight, and all are aboard at every launch.
  - `aid`: a support ship. `aid.fuel` is a reserve tank for other ships and `aid.charge` lets it recharge their batteries: Drogue (160), Wellspring (900), Dynamo (360, charges) and Lifeline (3,000, charges).
- **Fuel and battery:** every ship has a fuel tank and a battery sized from its hull (`tanksOf()`), shown as the gold and blue gauges under the hull bar. Tapping them, or Fuel and power in the pause menu, opens the fuel panel (`renderPower()`).
  - Engines burn fuel while they thrust: a full tank lasts `ENDURANCE` seconds at full throttle, and cruise burns more (`CRUISE_BURN`). A hyperdrive jump takes `JUMP_FUEL` of the tank, refunded if cancelled. Gates are free. Warnings show at 25% and 10%.
  - The battery feeds the guns (`volleyBat()`), turrets, the shield (a fifth of the battery, `shieldBat()`), fighter launches and the scanner. The reactor refills it in `BAT_REGEN_S` seconds, burning a little fuel (`CHARGE_FUEL`).
  - With an empty tank the engines stop and the ship drifts. The fuel panel then offers to burn Fuel cells from the hold (`FUEL_PER_CELL` units each), draw on a support ship's reserve, call a tanker for half a tank (`tankerFee()`, dearer in low security, not with pirates close), or eject. Ejecting carries the pilot to the nearest station (`eject()`). The ship stays in space with its cargo as a fleet record with `sp`, and the pilot takes a ship docked there or a free Wren.
  - The Services tab's Fuel and power card refills the tank, battery and reserve at the station's Fuel cell price (`fuelUnit()`, 40% of a cell's worth per unit) and `BAT_PRICE` per unit of charge.
  - Two refits raise them: Fuel tanks (+20% fuel and reserve a level) and Battery banks (+25% battery a level).
- **Weapons and ammunition:** every gun in `GUNS` has a `kind`.
  - Energy guns (pulse cannon, storm repeater, Hellfire cannon) draw on the battery for every volley (`volleyBat()`) and never run dry.
  - Kinetic guns (autocannon, scatter gun, lance driver, Basilisk fang) fire one round a barrel each volley from the magazine and draw almost no power, which leaves the battery for the shield (`canVolley()`, `fire()`). Rocks cost rounds too. The Fire button counts the rounds left, and a warning shows at 15%.
  - Rounds (`AMMO`, kind `round`): Slugs (standard), Flak shells (a proximity burst, `burst`, at 80% damage, good against fighters and torpedoes) and Armour-piercing rounds (+45% damage, and half of it gets through a warlord's shield, `ap`). When the loaded round runs out, another kind in the magazine is loaded (`loadRound()`).
  - Missiles (`AMMO`, kind `missile`) launch from the rack every hull carries. The missile button beside the shield launches the loaded type at the pirate nearest your nose (`launchMissile()`, `missileTarget()`); holding it, or the T key, switches type (`cycleMissile()`). Seeker missiles hit one target; Swarm pods split into four small missiles after different pirates; Heavy torpedoes are slow but their blast (`blast`) hits everything near, and half gets through a warlord's shield. A launch takes `MISSILE_BAT` battery and the launcher reloads in `MISSILE_CD` seconds. Weapon tuning adds half as much damage to missiles as to guns (`mdmg`).
  - Capacity comes from the hull and its guns (`magsOf()`: `magMax` rounds and `rackMax` missiles), and the Magazines refit adds 25% a level.
  - The Armory on the Services tab sells both (`renderArmory()`, `buyAmmo()`). Slugs and seekers are sold everywhere; the rest need a shipyard of their `grade`. Prices are 25% higher at outposts. The fuel panel also shows the ammunition aboard and loads another kind.
  - Wrecks give up ammunition: rounds when you fly kinetic guns, and now and then a seeker missile (always from a warlord).
  - A new hull leaves the yard with four seekers, and a full magazine of slugs if it mounts kinetic guns (`stockAmmo()`).
- **Ships in space:** stop within reach of one of your own parked ships and the dock button reads "Your ship". Its panel (`renderNearShip()`) can board it (the ship you leave is parked where you were, and your cargo moves across if it fits), refuel it or recharge it from a support ship's reserve, or send it home to the nearest station on autopilot if it has 15% fuel (`r.eta`, one to four minutes). Parked ships show in flight, on the radar, on the system map and in the logbook with Set course (`f:<uid>`). A recovery tug on the Yard tab brings one in from anywhere (`recoverFee()`).
- **Fleet:** players can own up to seven ships (`MAX_FLEET` stored, plus the one they fly). Ejecting or parking in space can take the fleet past that, up to `FLEET_HARD`. A save with `allShips` set holds every hull in `SHIPS`: `normalize()` lifts the limit and adds any missing hull, new and fuelled, at the last station docked at. Opening the game at `#allships` sets it and `#fewships` clears it; in the artifact the flag is set in the player's database save.
- **Reverse:** the speed slider has a seventh step below Stop (`throttleStep` -1, shown as Rev in coral). The main drive goes cold and bow thrusters push the ship backwards at `REVERSE_K` of its top speed with `REVERSE_PUSH` of its thrust, burning 60% of the fuel; S or the down arrow reaches it from Stop.
  - Ships also cost materials (`shipMats()`, from the price): hull plates, alloys and electronics for every hull, then machine parts, titanium, cobalt or helium-3, a family material (weapon cores, platinum, iridium or crystals), void matter and neutronium as the price climbs. A Monarch needs 72 plates, 72 alloys, 45 electronics, 51 parts, 40 titanium, 33 cobalt, 26 weapon cores, 11 void matter and 6 neutronium. Materials come from the station's storage first, then the hold. Missing trade goods are bought at the station's price; missing found materials block the sale.
  - At a shipyard, "Buy and keep both" pays full price and parks the current ship at that station, with its refits, paint and fittings. The new hull comes bare.
  - The Yard tab lists the fleet. A ship docked where you are can be flown (your cargo moves across if it fits) or sold for 60% of its price. A ship elsewhere can be ferried to you for a fee that grows with its price and the jumps between (`ferryFee()`).
- **Refits:**
  - There are seven refits (with Fuel tanks, Battery banks and Magazines), and Turret mounts on hulls with `mounts` (`upgMax()`). Each level costs more than the one before.
  - Each level past the first also uses goods from the hold: Electronics, Fuel cells or Alloys.
  - A shipyard's `grade` caps the level it can fit. Tamsin's yards reach 3 or 4, and Blackdock in Hollow reaches 8.
  - Each hull has a number of refit `slots`. Buying a smaller ship strips the levels that don't fit.
- **Hangar:**
  - Any station repaints your ship: hull colour, trim, markings, engine glow and canopy.
  - You can name your ship.
  - Shipyards sell fittings: one gun type (pulse, autocannon, scatter, lance, storm) and one module (tractor beam, scanner, shield capacitor, afterburner, repair drones). Repair drones (id `nanites`) weld 5% of the hull back every `DRONE_STEP` seconds, once `DRONE_WAIT` seconds pass without a hit, and show at work beside the ship. Each is bought once and swapped for free.
  - Mining heads (`HEADS`) fit only hulls with a `rig`: Standard, Tungsten, Diamond, Plasma bore and Resonance lattice. Each makes rocks break faster (`cut`). From Diamond up, a head also cuts one grade harder (`rig`), and Plasma and Resonance add units to every ore canister (`yield`). The better heads need Miners' Union ranks and higher-grade yards. A head is bought once like a fitting and tints the drills, cutter or nose lens in its colour.
- **Missions:** each board posts four contracts, one per guild. You can hold up to five (`MAX_ACTIVE`).
  - Militia: a bounty (a named ace and their wing at a marked position), a patrol (destroy N pirates), or at Elite and Legend stations a warlord hunt (`hunt`: a boss from `HUNT_BOSSES` at a marked position).
  - Traders' Guild: deliver N units of a good to a station, up to two jumps away, or escort a freighter (`escort`) to another station in the same system. The freighter (`convoys`) sets off once you are near, cruises while the lane is clear, waits when you fall behind and is ambushed twice on the way. Pirates of the mission go for it first. If it is destroyed the contract fails.
  - Miners' Union: bring N units of ore or a rare ore back to the station that posted it.
  - Survey Corps: scan a marked survey point (it needs a survey hull or the long-range scanner module), or a rescue (`rescue`): pirates wait by a wreck, you hold still beside it to take the survivors aboard (any ship can), and docking at the station that posted it completes it. Being towed puts the survivors back at the wreck.
  - Support contracts (Traders' Guild): a fuel run (`fuelrun`) to a freighter that ran dry, which needs `need` units of fuel from Fuel cells in the hold or a support ship's reserve; or a jump-start (`charge`) for a ship with dead batteries, which only a power tender (Dynamo or Lifeline) can do from its reserve. You hold still beside it, as for a rescue, and it pays on the spot. From tier 1 up, pirates wait by it.
  - A board posts one contract per guild slot: patrol, bounty or hunt; delivery or escort; mining order; survey or rescue (`missionBoard()`). It often adds a support contract too, more often while you fly a support ship.
  - Deliveries and mining orders are handed over on the Missions tab at the right station.
  - There are five difficulty tiers. The fifth, Legend, is posted at Blackdock and the deep outposts. Pay rises in the outer and deep systems.
  - When a combat mission is done, the rest of the wing breaks off. Pirates show up far less often for two minutes (`CALM_S`).
- **Adventures** (`STORIES`): six chains of steps, each posted once by one station and listed under Adventure on its Missions tab. `after` names an adventure to finish first, and `req` the guild ranks needed. An adventure takes one contract slot and can be dropped and begun again.
  - Steps (`stepGoal()`): `go` to a point (with an optional `wave` to destroy), `scan` a point by holding still, destroy a `boss`, `dock` at a station, `bring` goods to a station, or `escort` a freighter. A step's `text` is the briefing; `arrive` and `say` are shown on reaching a point or docking; `pay` is paid when the step is done. A lost freighter restarts its step.
  - The Silent Convoy (Port Meridian), Ashes of the Kiln (Rubble Yard), The Lantern Signal (Vesper High), Ghost Lights (Spire), Blood Tithe (Crown Station) and The Red Throne (Last Refuge, after Blood Tithe).
  - Finishing one pays its `pay` and `xp`, and five give a unique fitting (`unique: true`, never sold, shown only once owned): the Deepcore bore head, the Basilisk fang and Hellfire cannon guns, the Ghost veil module (random pirates find you half as often and packs spot you from half as far) and the Throne reactor module (three shield levels and 15% more damage).

## Saving

The artifact declares the `db` and `user` capabilities. Each player's save is one document at `data/users/<user id>/voyage`, private to that player. A copy is also kept in localStorage under `driftward-voyage-v2`. On load the game compares the two by `updatedAt` and keeps the newer one, and actions stay locked until that comparison finishes. Outside the artifact (the installed app) there is no account, so localStorage is the only copy.
- Save codes (Export save and Import save on the Services tab) are `DW1.` and the gzipped save JSON in base64, or `DW0.` and plain JSON where the browser cannot compress. Importing runs the save through `normalize()` and replaces this device's progress. `normalize()` sanitizes every save it loads, so new fields need a default there.
- `mats` lists the found materials the captain has scooped at least once. Saves from before it count what is in the hold.
- **Ship and world models:** `models/ships/<id>.glb` holds one model per hull (pirate hulls are `pirate-<kind>`), built from the game's own outlines and parts by `tools/blender-ships.py`; `models/world/` holds the four stations and the gate, built by `tools/blender-world.py` (`blender -b --factory-startup -P tools/blender-world.py`). Both use the shapes in `tools/blender_kit.py`. A station model has three parts, named objects `spin`, `fixed` and `arrays`, in the units of the old station drawing (wheel radius about 45, axis z); the gate is one part, `gate`, of radius 150. To rebuild them all after changing a hull in `SHIPS` or `PIRATE_MODELS`, run `node tools/ship-data.js`, then `blender -b --factory-startup -P tools/blender-ships.py` (add `-- <id> ...` for only some), then `node tools/pack-ships.js`, which writes them into `driftward.html` between the `SHIP-PACK` markers as one compressed block (about 1.1 MB; positions are stored to 1/4096 of a model's size and normals to 1/31). A model can also be opened in Blender, reshaped and exported over its .glb (glTF binary, default Y-up), keeping its object names (parts named `f<r|s>_<n>_<hinge x y z>_<axis x y z>_<degrees or length>` are the stowing parts: r swings about the axis through the hinge, s shrinks along the axis to that share of its length), the six materials `paint`, `glass`, `glow`, `metal`, `window` and `solar` (matched by name prefix) and the model's size and position; then run only the pack step. Models are in ship units, x forward, and the painting is projected straight down, so keep a reshaped model inside the hull's outline. Turrets are not in the models; the game adds them.
- Settings are kept per device in localStorage, not in the save: `driftward-muted`, `driftward-music`, `driftward-music-vol` and `driftward-sfx-vol` (0 to 1), `driftward-motion` (`reduce` or `full`), `driftward-3d` (`on` or `off`) and `driftward-buzz`.

- `save.at` is the last station docked at. Its system is the system you load into.
- Bounty missions carry a `sys`; older saves default to their giver's system.
- `look`, `gear` and `owned` hold the paint job, fitted gun, module and mining head (`gear.head`, default `stock`), and fittings bought.
- `guild` holds experience per guild. `found`, `charted` and `scanned` record exploration, and `data` holds unsold survey data. `seen` marks that the player has seen the notice about these features.
- `tut` is the first-voyage guide: `s` is the step (0 to `TUT_LAST`, or -1 when finished or skipped), `from` and `dest` the stations of the first trade run, `hold` the cargo when docking to sell, and `paid` whether the starter grant was paid. Saves from before the guide (with an `updatedAt` but no `tut`) skip it.
- `stories` lists the adventures finished. An adventure in progress is a mission of kind `story` with its `step`; hunts, escorts (with the freighter's `hp` and `waves` done) and rescues (`aboard`, `sprung`) are missions too, all checked by `cleanMission()`.
- `stash` holds stored goods: `{ station: { good: { q, c } } }`, units and average price paid. `normalize()` drops unknown stations and goods.
- `outposts` lists the player's outposts: `{ id, lvl, b, s, t, name }`, the site id, level 1 to 3, the structures built, the goods stored (fractional units), the time production was last worked out, and an optional name. `normalize()` drops unknown sites and structures, trims structures to the level's slots and keeps `t` from the future.
- `upg.turrets` is the Turret mounts refit, capped at the hull's `mounts`.
- `fuel`, `bat` and `aid` are the flown ship's fuel, battery and support reserve. Saves from before them start full.
- `ammo` holds the flown ship's ammunition by `AMMO` id, trimmed to its magazine and rack (`cleanAmmo()`). `load` is `{ round, missile }`, the kinds loaded. Saves from before ammunition get the yard's stock (`stockAmmo()`).
- `fleet` holds the stored ships: each has a `uid`, `ship`, `hull`, `upg`, `look`, `gear`, `fuel`, `bat`, `aid`, `ammo` and `at` (the station where it waits). A ship in space has `at: null`, `sp: { sys, x, y }` and its own `cargo` and `cost`. A ship sent home has `eta`, the time it docks. The ship you fly stays in the top-level fields. `normalize()` drops unknown hulls and sends ships at unknown or closed stations to Port Meridian.
- A save docked at a deep outpost whose system is no longer charted falls back to Port Meridian.
