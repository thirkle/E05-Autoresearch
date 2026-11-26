# Techniques: how the noseboost lap works

What the run and the chat show about making these laps. The examples are from the final run (`lap-anatomy.md`); the quotes are from the channel.

## 1. A lap is a chain of contacts

From lap 2 on, the car is almost never on its wheels. It flies at 800-1000 km/h, tumbling, and touches the map about 13 times a lap. Each contact does up to three jobs:

1. **re-accelerate** to the cap (a noseboost): 620-880 → 1000 km/h in 0.03-0.4 s;
2. **turn**: up to 160° in one contact (the arch and road-CP U-turns);
3. **collect a checkpoint** (the bugcp on the road CP, the platform turn, the ring-C touch).

Between contacts the trajectory is close to ballistic: gravity, drag (about 20-50 km/h per second) and the tumbling rotation. The inputs held when the car lands matter a lot, so inputs in the air are not free: Skycrafter found that changing only the **release time of an air brake** changed the result.

So a contact is judged by **where and when the next contact happens, and the car's speed and angle when it arrives**, not by the contact alone. igntuL put it as a trade-off: give up speed to land earlier, or keep speed and land later.

## 2. Anatomy of a noseboost (from the telemetry)

| Contact | Before | During | After |
|---|---|---|---|
| Lap 1 platform, 16.18-16.55 | 505 km/h, pitch −82° (nose down) | brake 77%, steer 0.48, 2 wheels touching, 35 ticks | 1000 km/h, 166° turn |
| Lap 3 grass, 50.26-50.32 | 876 km/h, pitch −78° | brake 100%, steer 0.81, 7 ticks | 1000 km/h, nearly straight |
| Lap 3 start straight, 54.71 | 624 km/h, pitch −88° | brake 100%, 3 ticks | 1000 km/h |
| Lap 3 blue wall, 53.22-53.55 | 811 km/h, pitch −73° | brake 97%, 32 ticks | 1000 km/h, 69° turn |

Common features: the car arrives **nose first (pitch −70 to −90° in ForeverTAS)**, the **brake is held**, and steering is usually partly applied. Short contacts (3-7 ticks) give speed with little turn; long ones (30-60 ticks) are turns.

## 3. Setting up the next nosepos

Most of the chat is about getting the **next nosepos** in the right place and the right direction:

- **Direction matters more than position.** Typical exchanges: "too much right", "might need to be more right to get the proper line", "a nosebug the wrong way", "flies a bit more left, pretty close to being able to hit bugcp facing forwards".
- **Height on an obstacle matters.** On the sculpture clip, lap 3 hit higher than laps 2 and 4 and kept the most speed (about 880 km/h); "higher probably better".
- **Bounce or no bounce.** Several sections offered a version with a bounce off a structure (the "sculpt biunc", the "turbine bounce", the "pole biunc") and one without. The bounce usually lands earlier at lower speed; the team tested both and compared the time at the next checkpoint.
- **Avoid landing on slopes.** When the sculpt bounce was improved to keep 885 km/h it "doesn't land on the slope anymore", which had blocked the platform nosepos.
- **Double nosebugs.** A nosebug left then right can set the angle where a single one can't (charlie's rings work). The final makes one ring touch instead.

## 4. Turning round: the arch and the road CP

Two U-turns per lap are the expensive moves:

- **The arch** (start of laps 2, 3, 4): the car crosses the line heading east at 950-990 km/h and must head west-north-west to the platform. It nosebugs on the multilap arch's sloped legs (Metal/Rubber, 16-44°). Lap 3's version (0.55 s, out at 999 km/h) was 0.4 s better than lap 2's (0.96 s, out at 968).
- **The road CP**: the car arrives from the rings and U-turns on the checkpoint block's border while collecting it (the bugcp). The lap-3 version loses only about 70 km/h.

How lap N ends decides how lap N+1 can begin. The submitted lap 3 crosses the line at 55.47 at 979 km/h without touching the arch. The alternative endings at 55.48 touch the arch on the line and go straight into the next U-turn. That is why the lap-4 work used them (see `lap4.md`).

## 5. Rings and checkpoints

- A ring checkpoint counts when any part of the car's collision shape touches the ring's trigger mesh. The car can be sideways or upside down.
- The ring frames are solid (Metal). Lap 3 touches ring C to redirect towards the road CP (918 → 1000 km/h), and both laps clip end ring 2 by accident, losing 230-320 km/h.
- igntuL's spreadsheet ignores the three rings as sectors ("it gets mega messy if I want to include rings"), but mufasa kept them for comparing wall touches.

## 6. Searching for a contact

The team's search pattern, which carries over to ForeverTAS:

1. Get *a* nosepos or nosebug at roughly the right spot, by hand or with a short bruteforce towards a point.
2. Bruteforce it to the cap (999) and keep **several different 999s** (igntuL posted six replays of the road-CP noseboost).
3. Bruteforce each towards the next goal: a target point, the next checkpoint, an "angle + speed" score, or (Jsap) a spin rate.
4. Compare the candidates at the next checkpoint (or the one after), not at the current one.
5. Post the whole input file; whoever is free continues from the best one.
