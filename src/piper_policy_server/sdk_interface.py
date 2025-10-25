# Piper SDK interface copied from piper-robot-server and adapted for standalone use.

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Iterable, Optional

logger = logging.getLogger(__name__)

try:
    from piper_sdk import C_PiperInterface_V2  # type: ignore
except ImportError:  # pragma: no cover - hardware SDK may not be available during testing
    C_PiperInterface_V2 = None  # type: ignore  # noqa: N816


JOINT_LIMITS_RAD = {
    "min": [-2.6179, 0.0, -2.967, -1.745, -1.22, -2.09439],
    "max": [2.6179, 3.14, 0.0, 1.745, 1.22, 2.09439],
}
DEG_TO_RAD = 0.017444
RAD_TO_DEG = 1 / DEG_TO_RAD
GRIPPER_ANGLE_MAX = 0.07  # 70mm


class PiperSDKInterface:
    """Thin wrapper around the Piper SDK object."""

    def __init__(self, port: str = "can0"):
        if C_PiperInterface_V2 is None:  # pragma: no cover - depends on local install
            raise ImportError("piper_sdk is not installed.")
        self.piper = C_PiperInterface_V2(port)
        self.piper.ConnectPort()
        while not self.piper.EnablePiper():
            time.sleep(0.01)
        # Initialise gripper to an open state
        self.piper.GripperCtrl(0, 1000, 0x01, 0)

        # Get the min and max positions for each joint and gripper
        angle_status = self.piper.GetAllMotorAngleLimitMaxSpd()
        self.min_pos = [pos.min_angle_limit for pos in angle_status.all_motor_angle_limit_max_spd.motor[1:7]] + [0]
        self.max_pos = [pos.max_angle_limit for pos in angle_status.all_motor_angle_limit_max_spd.motor[1:7]] + [
            10
        ]  # Gripper max position in mm

    def set_joint_positions(self, positions: Iterable[float]) -> None:
        joint_angles = []
        positions_list = list(positions)
        for i, pos in enumerate(positions_list[:6]):
            min_rad, max_rad = JOINT_LIMITS_RAD["min"][i], JOINT_LIMITS_RAD["max"][i]
            clipped_pos = min(max(pos, min_rad), max_rad)
            pos_deg = clipped_pos * RAD_TO_DEG
            joint_angle = round(pos_deg * 1e3)  # Convert to millidegrees
            joint_angles.append(joint_angle)

        gripper_position = min(max(positions_list[6], 0.0), GRIPPER_ANGLE_MAX)
        gripper_position_int = round(gripper_position * 1e6)

        self.piper.MotionCtrl_2(0x01, 0x01, 100, 0x00)
        self.piper.JointCtrl(*joint_angles)
        self.piper.GripperCtrl(gripper_position_int, 1000, 0x01, 0)

    def get_status(self) -> Dict[str, Any]:
        joint_status = self.piper.GetArmJointMsgs()
        gripper = self.piper.GetArmGripperMsgs()

        joint_state = joint_status.joint_state
        obs_dict = {
            "joint_0.pos": (joint_state.joint_1 / 1000) * DEG_TO_RAD,
            "joint_1.pos": (joint_state.joint_2 / 1000) * DEG_TO_RAD,
            "joint_2.pos": (joint_state.joint_3 / 1000) * DEG_TO_RAD,
            "joint_3.pos": (joint_state.joint_4 / 1000) * DEG_TO_RAD,
            "joint_4.pos": (joint_state.joint_5 / 1000) * DEG_TO_RAD,
            "joint_5.pos": (joint_state.joint_6 / 1000) * DEG_TO_RAD,
            "joint_6.pos": gripper.gripper_state.grippers_angle / 1000000,
        }

        return obs_dict

    def get_end_effector_pose(self) -> Dict[str, float]:
        pose = self.piper.GetArmEndPoseMsgs()
        x = pose.end_pose.X_axis * 1e-6  # Convert from mm to m
        y = pose.end_pose.Y_axis * 1e-6
        z = pose.end_pose.Z_axis * 1e-6
        roll = pose.end_pose.RX_axis * 1e-3 * DEG_TO_RAD
        pitch = pose.end_pose.RY_axis * 1e-3 * DEG_TO_RAD
        yaw = pose.end_pose.RZ_axis * 1e-3 * DEG_TO_RAD
        return {"x": x, "y": y, "z": z, "roll": roll, "pitch": pitch, "yaw": yaw}

    def get_connection_status(self) -> bool:
        return self.piper.get_connect_status()

    def disconnect(self) -> None:
        try:
            self.piper.DisconnectPort()
        except Exception as exc:  # pragma: no cover - safety net
            logger.warning("Error while disconnecting Piper SDK: %s", exc)


def ensure_sdk() -> None:
    if C_PiperInterface_V2 is None:
        raise ImportError("piper_sdk is not installed.")

