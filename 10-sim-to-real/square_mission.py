#!/usr/bin/env python3
"""
Take off and fly a 1 m square on a real optical-flow DEXI, then land.

This is the whole mission — the flow control lives in dexi_flow.py, so the
flight reads like the steps you'd describe out loud.
"""
import asyncio

import dexi_flow as dexi

ALTITUDE = 1.0   # hover height, meters
SIDE = 1.0       # square side, meters


async def main():
    drone = await dexi.connect()

    print("takeoff")
    await dexi.takeoff(drone, ALTITUDE)

    # Square corners, relative to wherever we took off.
    north0, east0 = dexi.position(drone)
    square = [
        (north0 + SIDE, east0),
        (north0 + SIDE, east0 + SIDE),
        (north0,        east0 + SIDE),
        (north0,        east0),
    ]

    for i, (north, east) in enumerate(square, 1):
        print(f"corner {i}: N={north:.1f} E={east:.1f}")
        await dexi.goto(drone, north, east, ALTITUDE)
        await dexi.hold(drone, 2.0, ALTITUDE)

    print("landing")
    await dexi.land(drone)


if __name__ == "__main__":
    asyncio.run(main())
