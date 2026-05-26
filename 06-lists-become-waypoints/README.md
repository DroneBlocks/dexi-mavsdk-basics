# Lesson 6 — Lists Become Waypoints

**Python concept:** lists, `for` loops.
**You'll end with:** a drone that flies a 1-meter square in offboard mode.

## The story

Up to now you've flown one move at a time. A real mission is a **sequence** — a list of places to go. Python lists hold them; a `for` loop walks through them; **offboard mode** flies the drone to each one.

## How drones think about position: NED

Drones use a coordinate system called **NED** — North, East, Down. Picture yourself standing where the drone takes off, looking north:

```
                  N (north)
                  │
                  │
   W (-east) ─────┼───── E (east)
                  │
                  │
                  S (-north)
```

And **down** means *down*. So **up is negative**.

```
   ground level: down =  0
   1 meter up:   down = -1
   3 meters up:  down = -3
```

If that feels weird, it is. Aviation has used NED forever, and PX4 inherited it.

## Your waypoints (a 1m square at 3m altitude)

```python
waypoints = [
    (1.0,  0.0, -3.0),   # 1m north of start
    (1.0,  1.0, -3.0),   # then 1m east
    (0.0,  1.0, -3.0),   # then 1m back south
    (0.0,  0.0, -3.0),   # back to start
]
```

Each tuple is `(north, east, down)`. All down values are `-3.0` because we're staying at 3 meters up.

## What to do

1. Open `06-lists-become-waypoints/starter.py`. Takeoff is already wired up.
2. Find `TODO 1` and create the `waypoints` list above.
3. At `TODO 2`, write a `for` loop that flies to each waypoint:
   ```python
   for north, east, down in waypoints:
       print(f"flying to N={north} E={east}")
       await drone.offboard.set_position_ned(PositionNedYaw(north, east, down, 0.0))
       await asyncio.sleep(5)   # we'll telemetry-wait in stretch
   ```
4. Run it. Watch the drone fly a square in the Unity sim.

## What's `set_position_ned`?

`PositionNedYaw(north, east, down, yaw)` is one waypoint. We pass it to `drone.offboard.set_position_ned(...)`, and the drone flies there. The fourth argument (`yaw`) is which way the drone faces — `0.0` means "keep facing north."

## ⚠️ The offboard rule you must not break

> **In offboard mode, PX4 needs a fresh setpoint at least every 0.5 seconds.** If setpoints stop arriving, PX4 assumes your code died and triggers a failsafe (typically a hold or a land).

**MAVSDK handles this for you.** When you call `set_position_ned(...)`, MAVSDK streams that setpoint in the background at ~20 Hz — well above the 2 Hz minimum — and keeps streaming it until you send a new one or call `offboard.stop()`. Your script can sleep, wait on telemetry, or do computation; the heartbeat keeps flowing.

The one way to break it: **your Python script dying.** A crash, a `Ctrl+C`, a hang — MAVSDK dies with the script, the heartbeat stops, and PX4 failsafes within about a second. That's the motivation for Lesson 7's `try / finally`.

## Two ways drones fly waypoints (a heads-up)

What you're doing here is called **offboard mode** — your code drives the drone, one setpoint at a time. PX4 also supports a second model called **mission mode**, where you upload a *plan* (a list of waypoints with rules like "loiter for 30s here") and tell PX4 to execute it on its own. We use offboard in this course because it's interactive — you can change your mind mid-flight, react to telemetry, build state machines. Mission mode is great for "here are 50 survey points, fly all of them and tell me when you're done." We may cover it in a future course.

## Stretch challenge

`asyncio.sleep(5)` is a guess (sound familiar from Lesson 5?). Write `wait_until_position(drone, n, e, d, tolerance=0.3)` using `drone.telemetry.position_velocity_ned()`. Compare `position.north_m`, `position.east_m`, and `position.down_m` to the target.

> Check your work against `solution.py` — it includes the `wait_until_position` stretch.

## Reference

`~/dexi-mavsdk/missions/box_mission.py` does the same idea but in body frame (forward/right relative to the drone). Compare your script to it once you finish.

## When you're done

Open Lesson 7: `cd ../07-when-things-go-wrong`
