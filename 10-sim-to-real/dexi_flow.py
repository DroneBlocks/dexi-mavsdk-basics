#!/usr/bin/env python3
"""
dexi_flow.py — real-hardware flight helpers for a GPS-denied optical-flow DEXI.

A DROP-IN for the sim helper (08-your-own-module/dexi_helpers.py): it exposes the
SAME functions — connect, takeoff_to, fly_to, safe_land (plus wait_until_altitude /
wait_until_position) — so your mission.py reads identically. To fly the real flow
drone instead of the sim, change one line:  `import dexi_flow as dexi`.

Only the INSIDES differ. On a flow drone there's no GPS/global position, so the sim
helper's action.takeoff() is refused and set_position_ned() lurches. This holds
position with continuous gentle velocity setpoints + a soft position loop. A
background controller keeps the drone parked on the last commanded point, so — like
the sim — it holds between commands (an `await asyncio.sleep(...)` hovers in place).

Requires the indoor-flow config (px4 configurator "DEXI Indoor (Flow Only)" profile:
optical flow + range height, GPS off, magnetometer off / gyro yaw).
"""
import asyncio

from mavsdk import System
from mavsdk.offboard import VelocityNedYaw, OffboardError

ADDRESS = "udpout://127.0.0.1:14540"

# Soft, indoor-safe gains: commanded velocity = gain * position_error, capped.
KP, V_MAX = 0.6, 0.35        # horizontal (m/s per m of error, max m/s)
KP_Z, VZ_MAX = 0.6, 0.30     # vertical, held off the range sensor

_now = {"north": 0.0, "east": 0.0, "range": 0.0, "yaw": 0.0}                # latest telemetry
_goal = {"north": 0.0, "east": 0.0, "alt": 0.0, "yaw": 0.0, "hold": False}  # point to hold


def _clamp(value, limit):
    return max(-limit, min(limit, value))


# --- telemetry, kept fresh by background tasks started in connect() ---
async def _track_position(drone):
    async for pv in drone.telemetry.position_velocity_ned():
        _now["north"], _now["east"] = pv.position.north_m, pv.position.east_m


async def _track_range(drone):
    async for d in drone.telemetry.distance_sensor():
        _now["range"] = d.current_distance_m


async def _track_yaw(drone):
    async for a in drone.telemetry.attitude_euler():
        _now["yaw"] = a.yaw_deg


# --- continuous controller: hold _goal with gentle velocity setpoints (~10 Hz) ---
async def _controller(drone):
    while True:
        if _goal["hold"]:
            vn = _clamp(KP * (_goal["north"] - _now["north"]), V_MAX)
            ve = _clamp(KP * (_goal["east"] - _now["east"]), V_MAX)
            vd = _clamp(KP_Z * (_now["range"] - _goal["alt"]), VZ_MAX)   # too high -> descend
            await drone.offboard.set_velocity_ned(VelocityNedYaw(vn, ve, vd, _goal["yaw"]))
        await asyncio.sleep(0.1)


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
    return _now["north"], _now["east"]


async def wait_until_altitude(drone, target_m, tolerance=0.3, timeout_s=30):
    """Wait until the rangefinder height is within `tolerance` of `target_m`."""
    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < timeout_s:
        if abs(_now["range"] - target_m) < tolerance:
            return
        await asyncio.sleep(0.1)


async def wait_until_position(drone, n, e, d, tolerance=0.3, timeout_s=30, settle_s=2.0):
    """Wait until within `tolerance` of local (n, e), then settle briefly."""
    start = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start < timeout_s:
        if abs(_now["north"] - n) < tolerance and abs(_now["east"] - e) < tolerance:
            await asyncio.sleep(settle_s)
            return
        await asyncio.sleep(0.1)


async def takeoff_to(drone, altitude_m):
    """Arm and climb gently to `altitude_m` above the floor, then hold."""
    async for health in drone.telemetry.health():
        if not health.is_armable:
            raise RuntimeError(
                "Not ready to arm. Check: RC kill switch off, mode switch in POSCTL, "
                "throttle down, battery charged.")
        break
    _goal.update(north=_now["north"], east=_now["east"], alt=altitude_m, yaw=_now["yaw"], hold=True)
    await drone.offboard.set_velocity_ned(VelocityNedYaw(0, 0, 0, _now["yaw"]))
    await drone.action.arm()
    await drone.offboard.start()
    asyncio.ensure_future(_controller(drone))    # start driving/holding the goal
    await wait_until_altitude(drone, altitude_m)
    await asyncio.sleep(2.0)                      # let optical flow settle


async def fly_to(drone, north, east, down, yaw=0.0):
    """Fly to local (north, east) at height `-down`, then hold there (NED: down<0 = up)."""
    _goal.update(north=north, east=east, alt=-down, yaw=yaw, hold=True)
    await wait_until_position(drone, north, east, down)


async def safe_land(drone):
    """Stop holding, land, and disarm."""
    print("landing safely")
    _goal["hold"] = False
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
