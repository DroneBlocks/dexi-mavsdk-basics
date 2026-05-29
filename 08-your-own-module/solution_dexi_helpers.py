#!/usr/bin/env python3
"""
dexi_helpers — solution reference.

Rename this to dexi_helpers.py if you want to use it directly.
"""

import asyncio
from mavsdk import System
from mavsdk.offboard import OffboardError, PositionNedYaw, VelocityBodyYawspeed


async def connect(address):
    drone = System()
    await drone.connect(system_address=address)
    async for state in drone.core.connection_state():
        if state.is_connected:
            return drone


async def wait_until_altitude(drone, target_m, tolerance=0.3, timeout_s=30):
    async def _loop():
        async for pos in drone.telemetry.position():
            if abs(pos.relative_altitude_m - target_m) < tolerance:
                print(f"reached {target_m}m")
                return
    try:
        await asyncio.wait_for(_loop(), timeout=timeout_s)
    except asyncio.TimeoutError:
        print(f"timeout: didn't reach {target_m}m in {timeout_s}s")


async def wait_until_position(drone, n, e, d, tolerance=0.3, timeout_s=30, settle_s=3.0):
    async def _loop():
        async for pv in drone.telemetry.position_velocity_ned():
            pos = pv.position
            if (abs(pos.north_m - n) < tolerance and
                    abs(pos.east_m - e) < tolerance and
                    abs(pos.down_m - d) < tolerance):
                print(f"reached N={n} E={e}")
                return
    try:
        await asyncio.wait_for(_loop(), timeout=timeout_s)
        # Let the drone settle at the waypoint before the next move
        await asyncio.sleep(settle_s)
    except asyncio.TimeoutError:
        print(f"timeout: didn't reach N={n} E={e} in {timeout_s}s")


async def takeoff_to(drone, altitude_m):
    await drone.offboard.set_velocity_body(VelocityBodyYawspeed(0, 0, 0, 0))
    try:
        await drone.offboard.start()
    except OffboardError:
        pass
    await asyncio.sleep(1.5)
    await drone.action.arm()
    try:
        await drone.offboard.stop()
    except OffboardError:
        pass
    await drone.action.set_takeoff_altitude(altitude_m)
    await drone.action.takeoff()
    await wait_until_altitude(drone, altitude_m)


async def fly_to(drone, north, east, down, yaw=0.0):
    await drone.offboard.set_position_ned(PositionNedYaw(north, east, down, yaw))
    try:
        await drone.offboard.start()   # safe to call again; swallow if already running
    except OffboardError:
        pass
    await wait_until_position(drone, north, east, down)


async def safe_land(drone):
    print("landing safely")
    await drone.action.land()
    await asyncio.sleep(10)
    try:
        await drone.action.disarm()
    except Exception:
        pass
