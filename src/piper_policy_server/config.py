"""Configuration dataclasses and defaults for the Piper policy server."""

from dataclasses import dataclass, field
from typing import Sequence


@dataclass
class ArmConfig:
    """Configuration for a single Piper arm."""

    name: str
    port: str
    id: str
    enabled: bool = True


@dataclass
class PolicyClientConfig:
    """Websocket client settings for the upstream OpenPI policy server."""

    host: str = "127.0.0.1"
    port: int = 8000
    api_key: str | None = None
    timeout: float = 5.0


@dataclass
class CameraConfig:
    """Configure a camera feed that should be included in the observation."""

    enabled: bool = False
    device: str | int = 0
    width: int = 640
    height: int = 480
    fps: int = 30
    key: str = "observation/image"
    resize_width: int | None = None
    resize_height: int | None = None
    convert_to_rgb: bool = True


@dataclass
class ObservationConfig:
    """Selects which observation components to publish to the policy."""

    include_timestamp: bool = True
    include_joint_dict: bool = True
    include_joint_list: bool = True
    include_joint_names: bool = True
    include_ee_pose: bool = True
    cameras: Sequence[CameraConfig] = field(default_factory=tuple)


@dataclass
class ServerConfig:
    """Full configuration for the policy bridge."""

    arms: Sequence[ArmConfig] = field(
        default_factory=lambda: (
            ArmConfig(name="left", port="left_piper", id="left_follower", enabled=True),
            ArmConfig(name="right", port="right_piper", id="right_follower", enabled=True),
        )
    )
    policy: PolicyClientConfig = field(default_factory=PolicyClientConfig)
    control_rate_hz: float = 20.0
    chunk_horizon: int = 1
    dry_run: bool = False
    observations: ObservationConfig = field(default_factory=ObservationConfig)
    visualize: bool = False
