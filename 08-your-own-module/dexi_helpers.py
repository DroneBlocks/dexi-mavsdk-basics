#!/usr/bin/env python3
"""
dexi_helpers — your reusable DEXI flight helpers.

TODO: move connect, takeoff_to, wait_until_altitude, wait_until_position,
fly_to, and safe_land into this file.
"""

import asyncio
from mavsdk import System
from mavsdk.offboard import OffboardError, PositionNedYaw, VelocityBodyYawspeed


# TODO: write `async def connect(address):` that returns a connected drone


# TODO: write `async def wait_until_altitude(drone, target_m, tolerance=0.3, timeout_s=30):`


# TODO: write `async def wait_until_position(drone, n, e, d, tolerance=0.3, timeout_s=30, settle_s=3.0):`


# TODO: write `async def takeoff_to(drone, altitude_m):`


# TODO: write `async def fly_to(drone, north, east, down):`
#       set_position_ned -> start offboard -> wait_until_position


# TODO: write `async def safe_land(drone):`
