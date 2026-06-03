#!/usr/bin/env python3
"""
Take off and fly a 1 m square on a real optical-flow DEXI, then land.

Reads just like a sim mission — same connect / takeoff_to / fly_to / safe_land
calls as the Lesson 8 helper. The only difference is the import: `dexi_flow`
provides those functions for real flow hardware (no GPS).
"""
import asyncio

import dexi_flow as dexi

ALTITUDE = 1.0          # hover height, meters
SIDE = 1.0              # square side, meters
DOWN = -ALTITUDE        # NED: "down" is negative for "up"


async def main():
    drone = await dexi.connect()

    await dexi.takeoff_to(drone, ALTITUDE)

    # Square corners, relative to wherever we took off.
    north0, east0 = dexi.position(drone)
    corners = [
        (north0 + SIDE, east0),
        (north0 + SIDE, east0 + SIDE),
        (north0,        east0 + SIDE),
        (north0,        east0),
    ]

    for i, (north, east) in enumerate(corners, 1):
        print(f"corner {i}: N={north:.1f} E={east:.1f}")
        await dexi.fly_to(drone, north, east, DOWN)

    await dexi.safe_land(drone)


if __name__ == "__main__":
    asyncio.run(main())
