import json
from typing import Dict, List, Any
from .exporter import Exporter


class SpeedscopeExporter(Exporter):
    """
    Exports telemetry trace data into Speedscope JSON format schema
    compatible with https://www.speedscope.app/
    """

    def __init__(self, filepath: str = "speedscope_profile.json"):
        self.filepath = filepath

    def export(self, summary: Dict[str, dict]) -> None:
        frames: List[Dict[str, str]] = []
        samples: List[List[int]] = []
        weights: List[float] = []

        frame_index_map: Dict[str, int] = {}

        for idx, (func_name, data) in enumerate(summary.items()):
            if func_name not in frame_index_map:
                frame_index_map[func_name] = len(frames)
                frames.append({"name": func_name, "file": data.get("filename", "")})

            frame_idx = frame_index_map[func_name]
            samples.append([frame_idx])
            weights.append(data.get("avg_ms", 0.0))

        speedscope_payload: Dict[str, Any] = {
            "$schema": "https://www.speedscope.app/file-format-schema.json",
            "shared": {
                "frames": frames
            },
            "profiles": [
                {
                    "type": "sampled",
                    "name": "Onkai Tracer Profile",
                    "unit": "milliseconds",
                    "startValue": 0,
                    "endValue": sum(weights),
                    "samples": samples,
                    "weights": weights,
                }
            ],
            "exporter": "onkai-tracer@0.1.0"
        }

        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(speedscope_payload, f, indent=2)
