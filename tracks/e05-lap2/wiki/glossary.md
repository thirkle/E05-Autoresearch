# Glossary

The team's vocabulary as used in the channel, with what the telemetry of the final run shows where that helps. Terms marked *(uncertain)* are not defined in the chat; the meaning is inferred from how they are used.

## Nose moves

| Term | Meaning |
|---|---|
| **nosepos** (nose position) | The car balanced on its nose. TMInterface showed pitch ≈ 86° at a nosepos (ForeverTAS's sign is the opposite, about −80 to −90°). It is the set-up state: "already nosepos", "insane nosepos", "nosepos at 49.7 with like 750 speed" |
| **nosebug**, nb | A nose-first contact while braking and steering. mufasa: "nosebug = brake + steer + accel". It turns the car sharply and usually adds speed. Described by direction ("nosebug left", "too far right", "a nosebug the wrong way") |
| **noseboost** | A nosebug used to gain speed ("noseboost = nosebug to gain speed"). In the run it takes the car from 620-880 km/h to the 1000 km/h cap in 3-35 ticks, with the brake held for most of the contact. "The 999" means it reached the cap |
| **nosestand** | Staying in nosepos for a while before going, to let the car stabilise: "you can probably nosestand for a bit and reach it". vogtek noted one set-up where you could only nosebug instantly: "can't wait like a few hundredth for the car to stabilise, it just bounces" |
| **nosespin** | Spinning on the nose (an idea for the rings, 11 Apr) |
| **nosejump** | A nosebug that launches the car high ("nosejump goes very high") |
| **noseplug** | mufasa's word in May 2025 for the lap-4 nose set-ups ("noseplug", "good noseplug"), probably a joke variant of nosebug |
| **bazooka** | A noseboost where the car spins fast forwards. Jsap's bruteforce "for bazooka noseboost" minimises the angular velocity about x (`bazooka.as`). Skycrafter's "smolbazooka" replay (52.74) uses it |
| **frontflip** | Releasing the brake lets the car flip forwards (thoman, rings section) |

## Contacts and places

| Term | Meaning |
|---|---|
| **bugcp** | A bug (nosebug) on a checkpoint block, collecting it and turning in one move. In laps 2-3 it is the road CP: a U-turn on its sloped Rubber border (lap 3: 48.67-49.16, 968 → 899 km/h, 162°) |
| **bugfin** | Presumably the same at the finish line; charlie got "0.48m away" from a bugfin target |
| **biunc** | "Bounce" (joke spelling), e.g. "sculpt biunc", "pole biunc", "keeps 885 at biunc" |
| **sculp(t) hit** | Clipping the sculpture bridge mid-flight to bend the trajectory; the run does it once a lap at about (400, 101, 154) |
| **gs** *(uncertain)* | Used for a redirecting contact, often on a ring or a checkpoint: "GS to cp", "gs on ring again", "a useless gs", "nosebug left and then gs would be miles better", "slowo gs if we get desperate". The expansion is never given |
| **bluewall** | Blue circuit border walls (surface Rubber). Used as a nosebug surface (lap 3: 53.22, 811 → 1000 km/h) |
| **road border** | Edge of a RoadMain block (Rubber); used for bounces and suggested for getting a 180° after the multilap |
| **wallhit** | Hitting a wall to change direction; discussed for the rings |
| **multilap** | The start/finish line block; also the checkpoint time there ("42.18 multilap", ".47 multilap") |
| **the arch** | The multilap arch; laps 2-4 start with a U-turn nosebug on its legs |
| **turbine** *(uncertain)* | "Turbine bounce", after the road CP: a bounce off a structure, probably a tube pillar |
| **statue** *(uncertain)* | 2023, probably the sculpture |

## Driving bugs and older terms

| Term | Meaning |
|---|---|
| **s4d** | A ground speed bug. mufasa described it as "braking to gain speed", igntuL as "donut bug while driving" (and the noseboost as a "donut bug while on nose"). charlie and vogtek's lap 1 used one before the jump |
| **ramm** | The "Rammstein" bug (a wall/edge speed bug); TMInterface has a "rammfinder". "The ramm is still usable" (2023 remake) |
| **uber** | Uberbug, a speed bug ("pole uber faster", 2024) |
| **bluebug, midroad (bug), sd** | Other bugs mentioned in 2023: "bluebug into sd", "midroad bug powerful enough to initiate noseboost on the ramp"; sd = speed drift |
| **yeet** | A big launch ("redid the yeet", "got the yeet a bit higher") |
| **booster trick** | Bruteforcing speed on straight-line turbo pads (lap 1) |
| **air brake** | Brake input while airborne; its release time changed results (Skycrafter, 13 Apr) |

## Process words

| Term | Meaning |
|---|---|
| **bf** | Bruteforce (TMInterface's search); "bf ate inputs", "throw that into a bruteforce" |
| **fill steer / fill inputs** | Writing a steer value on every tick so the bruteforce can change any of them |
| **999s** | Several variants of a contact that reach 999 km/h, kept so each can be bruteforced towards the next goal (igntuL's method) |
| **CP goal** | Current checkpoint time + best sector so far: the target for the next checkpoint. "+.1" was the agreed tolerance |
| **tradeoff section** | A section where you either give up speed to land earlier, or keep speed and land later (igntuL) |
| **impups / impops** | "Inputs" (joke spelling) |
| **thoman (verb)**, **DC** | Running jokes: "thoman" = remake a whole TAS to save 0.01 s; "DC" (after DELETE_CLUB) = a 0.01 s end improvement found by bruteforcing only the end |
| **lap pace** | The pace of the best lap so far, used to judge sectors ("same pace as lap 2") |
