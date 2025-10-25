# Piper Policy Server

`piper-policy-server` is a lightweight bridge that streams observations from
Piper robot arms to an upstream [OpenPI](https://github.com/google-deepmind/openpi)
policy over websockets, receives the predicted actions, and sends them back to
the arms via the Piper SDK. The design closely mirrors the teleoperation stack
in `piper-robot-server` while replacing the VR controller input with an
OpenPI policy client.

## Features

- Dual-arm (left/right) Piper support with simple dry-run mode for development.
- Observation payload includes joint states and end-effector pose for each arm.
- Observation pipeline is configurable: enable/disable timestamp, joint fields, end-effector pose, and attach camera feeds.
- Optional Meshcat visualization of arm joint states when `piper-robot-server` dependencies are available.
- Uses `openpi_client.WebsocketClientPolicy` so it is compatible with the
  standard OpenPI `serve_policy.py` websocket server.
- Action horizon helper that accepts either per-arm dictionaries or a chunk of
  dictionaries returned through the `"actions"` key.

## Installation

The package expects Python ≥ 3.10 and access to the proprietary `piper_sdk`
wheel that ships with the hardware.

```bash
cd piper-policy-server
pip install -e .
```

Ensure that the `openpi-client` package is available in the environment. You
can install it from the OpenPI repository:

```bash
pip install -e ../openpi/packages/openpi-client
```

## Usage

1. Launch an OpenPI websocket policy server on the machine that hosts the
   policy:

   ```bash
   uv run ../openpi/scripts/serve_policy.py --env=Aloha
   ```

2. Start the Piper policy bridge on the robot computer:

   ```bash
   piper-policy-server \
     --policy-host 192.168.1.20 \
     --policy-port 8000 \
     --rate 20 \
     --log-level INFO
   ```

   Pass `--dry-run` to exercise the control loop without touching hardware.

To enable the camera shown in `lsusb`, point to its device index and supply 
optional resolution overrides:

```bash
python scripts/mock_policy_server.py --port 8000 --random --log-level INFO

piper-policy-server \
  --policy-host 127.0.0.1 \
  --policy-port 8000 \
  --camera-device 0 \
  --camera-width 1280 \
  --camera-height 720 \
  --camera-key observation/front_camera \
  --visualize \
  --dry-run
```

The camera frame is converted to RGB `uint8` by default. Use `--camera-bgr`
if you prefer to keep OpenCV's native BGR ordering.

The server repeatedly builds an observation dictionary with the following
structure:

```python
{
    "timestamp": 1710000000.0,
    "left_arm": {
        "joint_names": ["joint_0.pos", ..., "joint_6.pos"],
        "joints": [0.1, ..., 0.05],
        "joints_dict": {"joint_0.pos": 0.1, ...},
        "ee_pose": {"x": 0.2, "y": 0.1, "z": 0.25, "roll": 0.0, "pitch": 1.57, "yaw": 0.0},
    },
    "right_arm": { ... },
}
```

You can trim this payload with flags such as `--no-timestamp`, `--no-joint-dict`,
`--no-joint-list`, `--no-joint-names`, or `--no-ee-pose`. Camera frames are added
under the key provided via `--camera-key` (default: `observation/image`).

The upstream policy should respond with either:

- A dictionary keyed by `"{arm}_arm"` containing joint targets in radians, e.g.

  ```python
  {
      "left_arm": {"joint_0.pos": 0.12, ..., "joint_6.pos": 0.04},
      "right_arm": {...}
  }
  ```

- Or an `"actions"` entry containing a list of such dictionaries. The bridge
  will store the list as an action horizon and apply the elements sequentially.

## Extending

- Adjust the observation payload without touching the code by using CLI flags
  (e.g. `--no-ee-pose`, `--no-joint-list`) or by instantiating your own
  `ObservationConfig`.
- Configure multiple cameras in `ServerConfig.observations.cameras`; each
  `CameraConfig` can specify device path, resolution, and dictionary key.
- Enable Meshcat visualization with `--visualize` (requires installing
  `piper-robot-server` and its dependencies in the same environment).
- The data model lives in `piper_policy_server.config` and can be customised to
  point at different CAN ports or to disable an arm entirely.
- `piper_policy_server.policy_loop.PolicyLoop` is the main loop; extend
  `_build_observation` or `_extract_action` if the policy expects different
  formats.
- For quick end-to-end tests without OpenPI, run `scripts/mock_policy_server.py`;
  it visualises camera frames (if OpenCV is installed) and echoes constant or
  random joint actions.
- Hardware interactions are encapsulated in `piper_policy_server.robot`.
