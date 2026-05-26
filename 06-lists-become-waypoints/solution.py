#!/usr/bin/env python3
"""
Lesson 6 — Lists Become Waypoints (solution)
"""

import asyncio
from mavsdk import System
from mavsdk.offboard import OffboardError, PositionNedYaw, VelocityBodyYawspeed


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


# Stretch: same idea as wait_until_altitude, but in 3D using position_velocity_ned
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


async def main():
    drone = System()
    # Connection string — pick one. See README for context.
    #   Simulator (this lesson):   udpin://0.0.0.0:14540
    #   Running on DEXI's Pi:      udpout://127.0.0.1:14540
    #   Host on DEXI's WiFi:       udpout://192.168.4.1:14540
    await drone.connect(system_address="udpin://0.0.0.0:14540")

    async for state in drone.core.connection_state():
        if state.is_connected:
            break
    print("Connected!")

    await takeoff_to(drone, 3.0)

    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, -3.0, 0.0))
    try:
        await drone.offboard.start()
    except OffboardError as e:
        print(f"offboard failed: {e._result.result}")

    waypoints = [
        (1.0, 0.0, -3.0),
        (1.0, 1.0, -3.0),
        (0.0, 1.0, -3.0),
        (0.0, 0.0, -3.0),
    ]

    for north, east, down in waypoints:
        print(f"flying to N={north} E={east}")
        await drone.offboard.set_position_ned(PositionNedYaw(north, east, down, 0.0))
        await wait_until_position(drone, north, east, down)

    try:
        await drone.offboard.stop()
    except OffboardError:
        pass

    print("Landing...")
    await drone.action.land()
    await asyncio.sleep(10)


if __name__ == "__main__":
    asyncio.run(main())
