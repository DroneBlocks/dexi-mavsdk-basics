#!/usr/bin/env python3
"""
Lesson 9 — Capstone (one possible solution: Photo Tour)

Mission description:
    Fly 5m out to four named "landmarks" in cardinal directions at 3m
    altitude. At each landmark, point the drone back toward the center
    (using fly_to's yaw parameter — see Lesson 8 helpers), print the
    battery, and "take a photo" (a placeholder print for now — a future
    course will flash the DEXI LED and capture an actual frame from the
    onboard camera). Then return home and land.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "08-your-own-module"))
# Use the worked solution helpers so this script flies regardless of whether
# the student has filled in their own dexi_helpers.py from Lesson 8.
from solution_dexi_helpers import connect, takeoff_to, fly_to, safe_land


LANDMARKS = {
    "north_overlook": ( 5.0,  0.0, -3.0, 180.0),   # face South (toward center)
    "east_garden":    ( 0.0,  5.0, -3.0, 270.0),   # face West
    "south_meadow":   (-5.0,  0.0, -3.0,   0.0),   # face North
    "west_pond":      ( 0.0, -5.0, -3.0,  90.0),   # face East
}


async def take_photo(drone, name):
    # Placeholder. In a future course we'll flash the DEXI LED and capture
    # an actual frame from the onboard camera. For now, just print.
    print(f"  📸 snap! [{name}]")


async def get_battery_percent(drone):
    async for bat in drone.telemetry.battery():
        return bat.remaining_percent


async def main():
    # Connection string — pick one. See README for context.
    #   Simulator (this lesson):   udpin://0.0.0.0:14540
    #   Running on DEXI's Pi:      udpout://127.0.0.1:14540
    #   Host on DEXI's WiFi:       udpout://192.168.4.1:14540
    drone = await connect("udpin://0.0.0.0:14540")
    try:
        await takeoff_to(drone, 3.0)

        for name, (n, e, d, yaw) in LANDMARKS.items():
            print(f"flying to {name}...")
            await fly_to(drone, n, e, d, yaw=yaw)
            battery = await get_battery_percent(drone)
            print(f"  arrived at {name} — battery {battery:.0f}%")
            await take_photo(drone, name)

        print("returning home...")
        await fly_to(drone, 0.0, 0.0, -3.0)
    finally:
        await safe_land(drone)


if __name__ == "__main__":
    asyncio.run(main())
