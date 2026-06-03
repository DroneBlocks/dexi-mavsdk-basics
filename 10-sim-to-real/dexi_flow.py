#!/usr/bin/env python3
"""
dexi_flow.py — simple flight helpers for a GPS-denied optical-flow DEXI (MAVSDK).

Your mission code stays tiny:  connect -> takeoff -> goto / hold -> land.
All the flow-specific control lives here: gentle velocity setpoints with a soft
position loop. This is what flies on a real optical-flow DEXI (where the usual
action.takeoff() / set_position_ned() don't, because there's no GPS).

Assumes the drone is in the indoor-flow config (the px4 configurator
"DEXI Indoor (Flow Only)" profile: optical flow + range height, mag off).
"""
import asyncio
from mavsdk import System
from mavsdk.offboard import VelocityNedYaw, OffboardError

ADDRESS = "udpout://127.0.0.1:14540"

# Soft, indoor-safe control gains: commanded velocity = gain * position_error, capped.
KP, V_MAX = 0.6, 0.35        # horizontal (m/s per m of error, max m/s)
KP_Z, VZ_MAX = 0.6, 0.30     # vertical, held off the range sensor

# Latest telemetry, kept fresh by background tasks started in connect().
_t = {"north": 0.0, "east": 0.0, "range": 0.0, "yaw": 0.0}


def _clamp(value, limit):
    return max(-limit, min(limit, value))


async def _track_position(drone):
    async for pv in drone.telemetry.position_velocity_ned():
        _t["north"], _t["east"] = pv.position.north_m, pv.position.east_m


async def _track_range(drone):
    async for d in drone.telemetry.distance_sensor():
        _t["range"] = d.current_distance_m


async def _track_yaw(drone):
    async for a in drone.telemetry.attitude_euler():
        _t["yaw"] = a.yaw_deg


async def connect(address=ADDRESS):
    """Connect, start telemetry, and return the drone once it's online."""
    drone = System()
    await drone.connect(system_address=address)
    async for state in drone.core.connection_state():
        if state.is_connected:
            break
    for task in (_track_position, _track_range, _track_yaw):
        asyncio.ensure_future(task(drone))
    await asyncio.sleep(1.0)          # let telemetry populate
    return drone


def position(drone):
    """Current (north, east) in meters, relative to where the EKF started."""
    return _t["north"], _t["east"]


async def _drive(drone, north, east, altitude):
    """One control step: gentle velocity toward (north, east) and `altitude`."""
    vn = _clamp(KP * (north - _t["north"]), V_MAX)
    ve = _clamp(KP * (east - _t["east"]), V_MAX)
    vd = _clamp(KP_Z * (_t["range"] - altitude), VZ_MAX)   # too high -> descend
    await drone.offboard.set_velocity_ned(VelocityNedYaw(vn, ve, vd, _t["yaw"]))


async def takeoff(drone, altitude=1.0, climb_rate=0.4):
    """Arm and climb gently to `altitude` m above the floor, then steady out."""
    async for health in drone.telemetry.health():
        if not health.is_armable:
            raise RuntimeError(
                "Not ready to arm. Check: RC kill switch off, mode switch in POSCTL, "
                "throttle down, battery charged.")
        break
    await drone.offboard.set_velocity_ned(VelocityNedYaw(0, 0, 0, _t["yaw"]))
    await drone.action.arm()
    await drone.offboard.start()
    while _t["range"] < altitude - 0.1:          # climb on the range sensor
        await drone.offboard.set_velocity_ned(VelocityNedYaw(0, 0, -climb_rate, _t["yaw"]))
        await asyncio.sleep(0.1)
    await hold(drone, 3.0, altitude)             # pause to let optical flow settle


async def goto(drone, north, east, altitude=1.0, tolerance=0.2, timeout=20.0):
    """Fly to local (north, east) at `altitude`; return when within `tolerance`."""
    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < timeout:
        await _drive(drone, north, east, altitude)
        if abs(north - _t["north"]) < tolerance and abs(east - _t["east"]) < tolerance:
            return
        await asyncio.sleep(0.1)


async def hold(drone, seconds, altitude=1.0):
    """Hold the current spot for `seconds`."""
    north, east = _t["north"], _t["east"]
    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < seconds:
        await _drive(drone, north, east, altitude)
        await asyncio.sleep(0.1)


async def land(drone):
    """Stop offboard, land, and disarm."""
    try:
        await drone.offboard.stop()
    except OffboardError:
        pass
    await drone.action.land()
    await asyncio.sleep(8)
    try:
        await drone.action.disarm()
    except Exception:
        pass
