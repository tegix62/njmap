# Scene kit: a modular way to show things on the map

Design, 29 November 2026. It grows out of Deep Jersey's directed scenes and is meant to be usable across the app.

## Why

What works, from the phone tests:
- The ridges forming, the lake draining, the rivers drawing themselves, and the lakes visibly filling.
- Heights that grow, then settle back.
- A shape lifting out for a beat, then going back onto the board.

What doesn't work:
- Pins blinking in while you read the panel.
- A camera that doesn't move to the thing being talked about.
- A map that barely changes.
- The same lesson repeated.
- Effects used for their own sake.

So the kit has two jobs:
1. Make it easy to say "show this, then this" so that every moment moves the camera to the subject and visibly changes the map.
2. Make it hard to do the things that failed: reading while watching, static maps, and effects that teach nothing.

## The idea in one line

A **scene** is a short list of **shots**. A shot is one idea (one thing to look at, one change) made from a few **moves**. The kit
takes care of timing, camera framing, captions, skipping, going back, battery and reduced motion, so each story only says *what* to
show.

## 1. Moves: the vocabulary

Each move knows three things:
- how to **play** (animated);
- how to **finish** (jump to its end state: used for skip, back, reduced motion and a hidden app);
- how to **clear** (leave nothing behind).

That is what makes every scene skippable, replayable and safe to leave halfway.

**Camera.** Every shot frames its subject unless it says not to.

| Move | What it does |
|---|---|
| `frame` | Fit a thing (a river, lake, county, region, place or box) in the free part of the screen, at a sensible tilt for its size. |
| `follow` | Move the camera along a line (a river, an old shoreline, a canal) while it draws. |
| `pushIn` / `pullOut` | Zoom toward or away from the subject with a little tilt change, to cut from context to detail. |
| `orbit` | Turn slowly around a subject for a set angle, then stop. Never endless. |
| `rest` | Hold still. The default between shots. Nothing is drawn while resting. |

**Emphasis.** "Look here."

| Move | What it does |
|---|---|
| `lift` | Raise a shape out of the board (a county, region, lake or ridge); everything else dims; then it drops back. |
| `isolate` | Dim everything except the subject without lifting it. Lighter than `lift`. |
| `outline` | Draw a shape's edge around it, like a pen. |
| `pulse` | Heights rise and settle. Optionally only around the subject. |
| `glow` | Briefly brighten a line or area (a ridge, a river, a fault). |

**Change.** "Something happened."

| Move | What it does |
|---|---|
| `draw` | A line appears along its course (a river, canal, ice edge or road), at a set speed. |
| `flow` | Moving dashes along a line in its direction (water, ice, lava, people, trade). |
| `fill` / `drain` | Water rises or falls in a lake or basin, as a raised body or a spreading area. |
| `spread` | An area grows from a point or line: the ice sheet advancing, lava flooding, sand building up, a town growing. |
| `recede` | The reverse of `spread`. |
| `swap` | Crossfade one state to another: then and now, before and after a dam. |
| `count` | A number ticks up or down on screen: years, feet, metres, people. |

**Explain.** "Here is why."

| Move | What it does |
|---|---|
| `section` | Draw a line across the map; a cross-section rises beside it from the real elevation along that line, coloured by the real rock units underneath, with their names and ages. Optionally exaggerated. This is the truthful version of the rock slices: a ridge is shown to be hard basalt standing above soft red shale *here*. |
| `measure` | A line between two places, with the distance or height difference written on it. |
| `label` | One named callout with a leader line to its spot. At most two on screen at a time. |
| `caption` | The one line of narration. It goes on the map, with only one at a time. |

## 2. Shots: how moves combine

A shot is written as data, not code:

```js
{ subject: { lake: 'Greenwood Lake' },        // what this shot is about; the camera frames it by default
  say: 'About 1765 a dam raises Long Pond for the ironworks',
  do: [{ fill: 'Greenwood Lake', to: 45 }],   // the change
  hold: 'short' }                              // how long to leave it on screen afterwards
```

The rules, which the kit enforces:
1. **One idea per shot.** One subject, one change and one caption.
2. **Camera first, then the change.** The caption appears with the camera move; the change starts when the camera arrives.
3. **Every shot changes the map visibly.** A shot whose only move is `label` or `caption` is refused by the checker.
4. **Times come from tokens, not milliseconds:** `beat` 0.6 s, `short` 1.4 s, `long` 2.6 s. Speeds are tokens too (a river draws at
   `steady`). Shots run one after another; `with` overlaps one with the one before it. Nobody writes `at: 7300` again.
5. **The scene ends at rest.** The panel comes back and nothing animates. Battery comes first.

**Patterns.** Sequences that recur, kept as templates. A story still writes its own shots; the templates just save typing.

| Pattern | Sequence |
|---|---|
| Establish → focus | Wide frame of the region, `lift` the subject, then `pushIn` to the detail. |
| Follow the water | `draw` and `follow` a river from source to mouth, then `label` where it ends. |
| Before / after | `swap` from then to now, with a `count` of the years between. |
| Why it stands up | `section` across a ridge, `glow` the hard layer, then `pulse`. |
| Build-up | Several `spread`s or `fill`s in time order, with a `count` of the date. |

## 3. The player: what the app gets

```js
const scene = createScene(map, ctx);   // one per mode
scene.play(shots, { onEnd });          // returns at once; runs the shots
scene.skip();                          // finish the current shot (tap the map)
scene.skipAll();                       // finish everything (the panel's "skip")
scene.stop();                          // clear and stop (leaving, Home, a hidden app)
scene.playing                          // true while running
```

What the player does for everyone:
- **The screen.** While a scene plays it calls `ctx.onScene(true)`. Deep Jersey shrinks its panel to a strip; another mode can hide
  its HUD. It calls `ctx.onScene(false)` at the end.
- **Free space.** Framing uses `ctx.padding()`, so subjects land in the part of the screen you can see.
- **Timers.** A single registry, cleared on stop. A hidden app (the `visibilitychange` event) finishes the current shot and pauses.
- **Reduced motion.** Moves finish instantly, cuts replace flights, and captions stay up longer.
- **Rest.** No camera animation once a scene has ended, and `flow` and `glow` stop.
- **A checker.** `checkShots(shots, refs)` runs in Node, like `deep-stories.cjs`. It rejects unknown moves, unknown subjects, shots
  with no visible change, and captions over 90 characters.

## 4. Data the moves need

What exists today:
- rivers, lakes and ridges (`data/deep/water.json`, `nj-geoms.json`);
- counties and towns (the app's boundaries);
- regions (`provinces.json`);
- rock units (`rocks.json`);
- elevation (the terrain tiles);
- the ice edge and lake stages.

What is new:
- **`section`** samples elevation along its line from the terrain tiles already loaded (`map.queryTerrainElevation`), and the rock
  units from `rocks.json` by point-in-polygon at intervals. No new download.
- **`spread`** needs the shape to grow into and a starting point or line. It is done with a growing mask circle (or band) clipped to
  the shape, so there is no per-frame geometry work.
- **`count`** is HTML over the map, with no map work.

## 5. Across the app

- **Deep Jersey:** everything, and the existing one-off animations (lava, ice, the lake draining, the land rising) become moves:
  `spread` + `swap` + `count`.
- **Map quizzes:** the reveal after an answer is a two-shot scene: `frame` and `outline` the right place, then `measure` from the one
  you picked.
- **Drive games:** a route preview is `draw` + `follow`. Passing a landmark is `lift` on its building for a beat.
- **Trees:** where a tree grows is `spread` over its range.
- **Manhattan:** neighbourhood borders are `outline`; old shorelines are `swap`.

Each mode keeps its own look. The kit supplies motion and timing, not colours.

## Non-goals

- A general animation engine, or a timeline editor.
- Anything 3D beyond what MapLibre draws: no three.js in the kit.
- Sound.

## Anti-goals (failure even if it works)

- Shots that don't change the map.
- Pins as the main event.
- Endless motion.
- A caption you must read while something else moves elsewhere.
- Moves used to decorate rather than explain.

## Approaches considered

1. **A declarative shot list with a small player** (picked). Stories stay data. The checker can enforce the rules. Skip, back and
   reduced motion come free from each move's finish step.
2. **Hand-written animation functions per story** (what `lavaFloods`, `playIce` and `drainLake` are). Fully flexible, but every
   story re-solves camera, timing, skipping and cleanup, and the rules can't be checked.
3. **An external animation library** (a timeline/tween library). Smoother easing, but a new dependency for a static app, and it
   still needs the map-specific moves written by hand.

## Build order (proposal)

1. **The player and the camera, caption and rest moves**, with timing tokens, skip, stop and reduced motion. Port today's
   `runScript` scripts onto it.
2. **The change moves:** `draw`, `flow`, `fill`/`drain`, `swap`, `count`.
3. **Emphasis:** `lift`, `isolate`, `outline`, `pulse`, `glow`.
4. **`section`**, the true cross-section. The biggest single gain for "why is this ridge here".
5. **`spread` / `recede`**. Port the ice, lava and sand animations onto it.
6. **First use outside Deep Jersey:** the map quiz reveal.

Each step ships with its move tests (in Node, on the shot checker and each move's finish state) and one Deep Jersey story rebuilt to
use it.
