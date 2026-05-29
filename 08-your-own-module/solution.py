#!/usr/bin/env python3
"""
Lesson 8 — solution flight script.

This is the working reference flight for Lesson 8. It imports the helpers
from `solution_dexi_helpers.py` so you can see the lesson work end-to-end
without first filling in your own `dexi_helpers.py`.

When you do the lesson yourself, run `mission.py` instead — it imports
from `dexi_helpers.py`, which you'll write.
"""

import asyncio
from solution_dexi_helpers import connect, takeoff_to, fly_to, safe_land


async def main():
    # Connection string — pick one. See README for context.
    #   Simulator (this lesson):   udpin://0.0.0.0:14540
    #   Running on DEXI's Pi:      udpout://127.0.0.1:14540
    #   Host on DEXI's WiFi:       udpout://192.168.4.1:14540
    drone = await connect("udpin://0.0.0.0:14540")
    try:
        await takeoff_to(drone, 3.0)
        # fly a 1-meter square
        waypoints = [(1.0, 0.0, -3.0), (1.0, 1.0, -3.0), (0.0, 1.0, -3.0), (0.0, 0.0, -3.0)]
        for north, east, down in waypoints:
            await fly_to(drone, north, east, down)
    finally:
        await safe_land(drone)


if __name__ == "__main__":
    asyncio.run(main())
