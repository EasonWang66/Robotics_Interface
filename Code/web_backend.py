"""Small local API for the public robotics-interface portfolio demo."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import subprocess
import threading
import webbrowser
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")
DOMAINS = ["box_packing"]
ARM_SIDES = ("left", "right")
BIMANUAL = True
ROS_ACCESSIBLE = False
ROBOT_NAME = "portfolio_robot"
GRIPPER_MIN = 10
GRIPPER_MAX = 90


def bimanual_robot_name(arm: str) -> str:
    """Return a readable simulated robot name for the public demo."""
    return f"portfolio_{arm}_arm"


class ApiError(Exception):
    """An expected request error that should be returned as JSON."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def safe_name(value: str, label: str = "name") -> str:
    """Reject path traversal and shell-like values used in file paths."""
    if not value or not SAFE_NAME.fullmatch(value):
        raise ApiError(HTTPStatus.BAD_REQUEST, f"Invalid {label}.")
    return value


def skill_key(skill: str) -> str:
    """Match the rosbag filename convention used by the legacy interface."""
    return re.sub(r"\s+", "_", skill.strip())


@dataclass
class Recording:
    process: subprocess.Popen[Any] | None
    path: Path


class SkillsService:
    """Filesystem and robot operations shared by all HTTP handlers."""

    def __init__(
        self,
        repo_root: Path,
        ros_enabled: bool = ROS_ACCESSIBLE,
        participant_root: Path | None = None,
    ):
        self.repo_root = repo_root.resolve()
        self.data_root = self.repo_root / "Data"
        self.participant_root = (participant_root or self.data_root / "Skills_Dataset").resolve()
        self.results_root = self.repo_root / "Results"
        self.web_root = self.repo_root / "web" / "dist"
        self.ros_enabled = ros_enabled
        self._recordings: dict[str, Recording] = {}
        self._lock = threading.Lock()

    def participant_domain(self, participant: str, domain: str) -> Path:
        participant = safe_name(participant, "participant ID")
        domain = safe_name(domain, "domain")
        if domain not in self.domain_names():
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown domain.")
        path = self.participant_root / participant / domain
        path.mkdir(parents=True, exist_ok=True)
        return path

    def log(self, participant: str, domain: str, message: str) -> None:
        path = self.participant_domain(participant, domain) / "interface_usage.txt"
        with path.open("a", encoding="utf-8") as stream:
            stream.write(f"{datetime.now().isoformat(timespec='seconds')} | {message}\n")

    def bootstrap(self) -> dict[str, Any]:
        arms = [
            {"side": side, "label": f"{side.title()} Arm", "robotName": bimanual_robot_name(side)}
            for side in ARM_SIDES
        ] if BIMANUAL else [{"side": "single", "label": "Robot Arm", "robotName": ROBOT_NAME}]
        return {
            "domains": self.domain_names(),
            "protectedDomains": DOMAINS,
            "rosAccessible": self.ros_enabled,
            "robotName": ROBOT_NAME,
            "bimanual": BIMANUAL,
            "arms": arms,
            "gripper": {"min": GRIPPER_MIN, "max": GRIPPER_MAX, "open": 45, "closed": 85},
        }

    def domain_names(self) -> list[str]:
        """Read enabled domains without exposing inactive research folders."""
        path = self.data_root / "Task_Descriptions" / "enabled_domains.json"
        if path.exists():
            enabled = json.loads(path.read_text(encoding="utf-8"))
            return sorted(set(enabled))
        return DOMAINS.copy()

    def _save_domain_names(self, enabled: list[str]) -> None:
        """Persist Visit 3 additions separately from Python source code."""
        path = self.data_root / "Task_Descriptions" / "enabled_domains.json"
        path.write_text(json.dumps(sorted(set(enabled)), indent=2), encoding="utf-8")

    def tasks(self, domain: str) -> list[dict[str, Any]]:
        domain = safe_name(domain, "domain")
        base = self.data_root / "Task_Descriptions" / domain
        if not base.exists():
            return []
        result = []
        for task_dir in sorted(base.glob("task*"), key=lambda p: int(p.name[4:]) if p.name[4:].isdigit() else 9999):
            description = task_dir / "task_desc.txt"
            if task_dir.is_dir() and description.exists():
                result.append({"index": int(task_dir.name[4:]), "description": description.read_text(encoding="utf-8").strip()})
        return result

    def read_skills(self, participant: str, domain: str) -> list[dict[str, str]]:
        base = self.participant_domain(participant, domain)
        names_path = base / "skills.txt"
        descriptions_path = base / "skill_descriptions.json"
        names = names_path.read_text(encoding="utf-8").splitlines() if names_path.exists() else []
        descriptions = json.loads(descriptions_path.read_text(encoding="utf-8")) if descriptions_path.exists() else {}
        return [{"name": name.strip(), "description": descriptions.get(name.strip(), "")} for name in names if name.strip()]

    def save_skills(self, participant: str, domain: str, skills: Any) -> list[dict[str, str]]:
        if not isinstance(skills, list):
            raise ApiError(HTTPStatus.BAD_REQUEST, "skills must be a list.")
        cleaned: list[dict[str, str]] = []
        seen = set()
        for item in skills:
            name = str(item.get("name", "")).strip() if isinstance(item, dict) else ""
            description = str(item.get("description", "")).strip() if isinstance(item, dict) else ""
            if name and name not in seen:
                cleaned.append({"name": name, "description": description})
                seen.add(name)
        base = self.participant_domain(participant, domain)
        (base / "skills.txt").write_text("".join(f"{item['name']}\n" for item in cleaned), encoding="utf-8")
        (base / "skill_descriptions.json").write_text(
            json.dumps({item["name"]: item["description"] for item in cleaned}, indent=2), encoding="utf-8"
        )
        self.log(participant, domain, f"Saved skills: {[item['name'] for item in cleaned]}")
        return cleaned

    def demos(self, participant: str, domain: str, skill: str | None = None) -> list[dict[str, Any]]:
        base = self.participant_domain(participant, domain)
        demo_dir = base / "demos"
        demo_dir.mkdir(exist_ok=True)
        mapping_path = base / "skill_object_mapping.json"
        mappings = json.loads(mapping_path.read_text(encoding="utf-8")) if mapping_path.exists() else {}
        prefix = f"{skill_key(skill)}_demo" if skill else ""
        saved = [
            {"file": path.name, "skill": path.name.split("_demo")[0], "object": mappings.get(path.name, ""), "bytes": path.stat().st_size}
            for path in sorted(demo_dir.glob("*.bag")) if not prefix or path.name.startswith(prefix)
        ]
        if skill and not saved:
            demo_name = f"{skill_key(skill)}_demo_portfolio"
            return [{"file": demo_name, "skill": skill_key(skill), "object": mappings.get(demo_name, ""), "bytes": 0}]
        return saved

    def set_mapping(self, participant: str, domain: str, demo: str, object_name: str) -> None:
        demo = safe_name(demo, "demo filename")
        base = self.participant_domain(participant, domain)
        path = base / "skill_object_mapping.json"
        mappings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if object_name:
            mappings[demo] = object_name
        else:
            mappings.pop(demo, None)
        path.write_text(json.dumps(mappings, indent=2), encoding="utf-8")
        self.log(participant, domain, f"Mapped {demo} to {object_name or '<none>'}")

    def final_frame(self, participant: str, domain: str, demo: str) -> bytes:
        """Return the portfolio image used in place of a private rosbag."""
        safe_name(demo, "demo filename")
        self.participant_domain(participant, domain)
        path = self.data_root / "Portfolio_Demo" / "final-frame.png"
        if not path.exists():
            raise ApiError(HTTPStatus.NOT_FOUND, "Portfolio demo image is missing.")
        return path.read_bytes()

    def select_from_final_frame(
        self, participant: str, domain: str, demo: str, x: Any, y: Any
    ) -> dict[str, str]:
        """Map a click to a labeled region in the public portfolio image."""
        try:
            pixel_x, pixel_y = int(x), int(y)
        except (TypeError, ValueError) as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Invalid image coordinates.") from exc
        if pixel_x < 0 or pixel_y < 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Image coordinates must be positive.")
        labels = self.objects(domain)
        image_bytes = self.final_frame(participant, domain, demo)
        image_width = int.from_bytes(image_bytes[16:20], "big") if len(image_bytes) >= 24 and image_bytes.startswith(b"\x89PNG") else 642
        object_name = labels[min(len(labels) - 1, pixel_x * len(labels) // max(1, image_width))]
        self.set_mapping(participant, domain, demo, object_name)
        self.log(participant, domain, f"Selected {object_name} from final mask for {demo}")
        return {"object": object_name}

    def delete_demo(self, participant: str, domain: str, demo: str) -> None:
        demo = safe_name(demo, "demo filename")
        base = self.participant_domain(participant, domain)
        path = base / "demos" / demo
        if not path.exists():
            if demo.endswith("_demo_portfolio"):
                return
            raise ApiError(HTTPStatus.NOT_FOUND, "Demo does not exist.")
        path.unlink()
        mapping_path = base / "skill_object_mapping.json"
        if mapping_path.exists():
            mappings = json.loads(mapping_path.read_text(encoding="utf-8"))
            mappings.pop(demo, None)
            mapping_path.write_text(json.dumps(mappings, indent=2), encoding="utf-8")
        self.log(participant, domain, f"Deleted demo {demo}")

    def recipe(self, participant: str, domain: str, task_index: int) -> list[dict[str, str]]:
        path = self.participant_domain(participant, domain) / f"task{task_index}" / "recipe.txt"
        if not path.exists():
            return []
        result = []
        for line in path.read_text(encoding="utf-8").splitlines():
            skill, _, object_name = line.partition("|")
            if skill.strip():
                result.append({"skill": skill.strip(), "object": object_name.strip()})
        return result

    def save_recipe(self, participant: str, domain: str, task_index: int, recipe: Any) -> list[dict[str, str]]:
        if not isinstance(recipe, list):
            raise ApiError(HTTPStatus.BAD_REQUEST, "recipe must be a list.")
        available = {item["name"] for item in self.read_skills(participant, domain)}
        cleaned = []
        for item in recipe:
            skill = str(item.get("skill", "")).strip() if isinstance(item, dict) else ""
            object_name = str(item.get("object", "")).strip() if isinstance(item, dict) else ""
            if skill not in available:
                raise ApiError(HTTPStatus.BAD_REQUEST, f"Unknown skill: {skill}")
            if not self.demos(participant, domain, skill):
                raise ApiError(HTTPStatus.BAD_REQUEST, f"{skill} needs at least one demonstration.")
            cleaned.append({"skill": skill, "object": object_name})
        path = self.participant_domain(participant, domain) / f"task{task_index}" / "recipe.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{item['skill']}|{item['object']}\n" for item in cleaned), encoding="utf-8")
        self.log(participant, domain, f"Saved task {task_index + 1} recipe: {cleaned}")
        return cleaned

    def objects(self, domain: str) -> list[str]:
        domain = safe_name(domain, "domain")
        objects_path = self.data_root / "Task_Descriptions" / domain / "objects.txt"
        if objects_path.exists():
            result = []
            for line in objects_path.read_text(encoding="utf-8").splitlines():
                match = re.fullmatch(r"\s*(.+?)\s*(?:\((\d+)\))?\s*", line)
                if not match:
                    continue
                name = skill_key(match.group(1).lower())
                count = int(match.group(2) or 1)
                result.extend(f"{name}_{index}" for index in range(count))
            return result
        return ["sand", "lime", "miniature", "mixing_bin"]

    def domain_definition(self, domain: str) -> dict[str, Any]:
        """Load the editable Visit 3 description, objects, and tasks."""
        domain = safe_name(domain, "domain")
        base = self.data_root / "Task_Descriptions" / domain
        knowledge = base / "domain_knowledge.txt"
        objects = base / "objects.txt"
        return {
            "domain": domain,
            "description": knowledge.read_text(encoding="utf-8").strip() if knowledge.exists() else "",
            "objects": objects.read_text(encoding="utf-8").strip() if objects.exists() else "",
            "tasks": [item["description"] for item in self.tasks(domain)],
        }

    def save_domain_definition(self, domain: str, definition: Any) -> dict[str, Any]:
        """Save Visit 3 domain text using the existing folder format."""
        domain = safe_name(domain, "domain")
        description = str(definition.get("description", "")).strip()
        objects = str(definition.get("objects", "")).strip()
        tasks = definition.get("tasks", [])
        if not description or not isinstance(tasks, list) or not tasks or any(not str(task).strip() for task in tasks):
            raise ApiError(HTTPStatus.BAD_REQUEST, "A domain description and at least one complete task are required.")
        base = self.data_root / "Task_Descriptions" / domain
        base.mkdir(parents=True, exist_ok=True)
        (base / "domain_knowledge.txt").write_text(f"{description}\n", encoding="utf-8")
        (base / "objects.txt").write_text(f"{objects}\n" if objects else "", encoding="utf-8")
        existing = [path for path in base.glob("task*") if path.is_dir()]
        for index, task in enumerate(tasks):
            task_dir = base / f"task{index}"
            task_dir.mkdir(exist_ok=True)
            (task_dir / "task_desc.txt").write_text(f"{str(task).strip()}\n", encoding="utf-8")
        for task_dir in existing:
            suffix = task_dir.name[4:]
            if suffix.isdigit() and int(suffix) >= len(tasks):
                shutil.rmtree(task_dir)
        return self.domain_definition(domain)

    def create_domain(self, name: str) -> dict[str, Any]:
        """Create a normalized domain folder for Visit 3 editing."""
        domain = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
        domain = safe_name(domain, "domain")
        if domain in self.domain_names() or (self.data_root / "Task_Descriptions" / domain).exists():
            raise ApiError(HTTPStatus.CONFLICT, "That domain already exists.")
        base = self.data_root / "Task_Descriptions" / domain
        (base / "task0").mkdir(parents=True)
        (base / "domain_knowledge.txt").write_text("", encoding="utf-8")
        (base / "objects.txt").write_text("", encoding="utf-8")
        (base / "task0" / "task_desc.txt").write_text("", encoding="utf-8")
        self._save_domain_names([*self.domain_names(), domain])
        return self.domain_definition(domain)

    def delete_domain(self, domain: str) -> None:
        """Delete a user-created domain; configured study domains are protected."""
        domain = safe_name(domain, "domain")
        if domain in DOMAINS:
            raise ApiError(HTTPStatus.CONFLICT, "Configured study domains cannot be deleted.")
        path = self.data_root / "Task_Descriptions" / domain
        if not path.exists():
            raise ApiError(HTTPStatus.NOT_FOUND, "Domain does not exist.")
        shutil.rmtree(path)
        self._save_domain_names([name for name in self.domain_names() if name != domain])

    def visit_state(self, participant: str) -> dict[str, Any]:
        """Load persistent progress shared by the visit-selection screens."""
        participant = safe_name(participant, "participant ID")
        path = self.participant_root / participant / "visit_state.json"
        if not path.exists():
            return {"completedVisitOneDomains": []}
        state = json.loads(path.read_text(encoding="utf-8"))
        return {"completedVisitOneDomains": state.get("completedVisitOneDomains", [])}

    def complete_visit_one_domain(self, participant: str, domain: str) -> dict[str, Any]:
        """Persist the domain lock after its Visit 1 video reaches the end."""
        participant = safe_name(participant, "participant ID")
        domain = safe_name(domain, "domain")
        state = self.visit_state(participant)
        completed = set(state["completedVisitOneDomains"])
        completed.add(domain)
        state["completedVisitOneDomains"] = sorted(completed)
        path = self.participant_root / participant / "visit_state.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        self.log(participant, domain, "Completed Visit 1 domain video")
        return state

    def completion_video(self, domain: str) -> Path:
        """Return the newest prepared video stored with a domain description."""
        domain = safe_name(domain, "domain")
        base = self.data_root / "Task_Descriptions" / domain
        videos = [path for path in base.rglob("*") if path.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv"}]
        public_video = self.repo_root / "web" / "public" / "assets" / "box-packing-completion.MOV"
        if domain == "box_packing" and public_video.exists():
            videos.append(public_video)
        if not videos:
            raise ApiError(HTTPStatus.NOT_FOUND, "No completion video was found for this domain.")
        return max(videos, key=lambda path: path.stat().st_mtime)

    def _legacy(self):
        import legacy_interface
        return legacy_interface

    def _robot_targets(self, arm: str | None) -> list[str]:
        """Resolve a UI arm selection into one or both Kinova prefixes."""
        if not BIMANUAL:
            return [ROBOT_NAME]
        if arm in (None, "both"):
            return [bimanual_robot_name(side) for side in ARM_SIDES]
        if arm not in ARM_SIDES:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Unknown robot arm.")
        return [bimanual_robot_name(arm)]

    def _run_robot_command(self, command: str) -> None:
        """Run one command through the existing ROS terminal adapter."""
        self._legacy().run_terminal_command(command)

    def robot_action(self, action: str, value: Any = None, arm: str | None = None) -> dict[str, Any]:
        targets = self._robot_targets(arm)
        if not self.ros_enabled:
            return {"simulated": True, "action": action, "value": value, "arm": arm or "both", "targets": targets}
        closure = None
        if action in {"gripper", "open_gripper", "close_gripper"}:
            requested = value if action == "gripper" else (45 if action == "open_gripper" else 85)
            closure = max(GRIPPER_MIN, min(GRIPPER_MAX, int(requested)))
        for target in targets:
            if closure is not None:
                self._run_robot_command(f"rosrun kinova_demo fingers_action_client.py {target} percent -- {closure} {closure} {closure}")
            elif action == "reset_arm":
                command = f"rosrun kinova_demo joints_action_client.py -v {target} degree -- -90 180 180 90 180 90 180"
                self._run_robot_command(command)
                self._run_robot_command(command)
            elif action == "unlock_arm":
                self._run_robot_command(f"rosservice call /{target}_driver/in/start_force_control")
            elif action == "lock_arm":
                self._run_robot_command(f"rosservice call /{target}_driver/in/stop_force_control")
            elif action == "calibrate":
                self._run_robot_command(f"rosservice call /{target}_driver/in/set_zero_torques")
            else:
                raise ApiError(HTTPStatus.BAD_REQUEST, "Unknown robot action.")
        return {"simulated": False, "action": action, "value": closure if closure is not None else value, "arm": arm or "both", "targets": targets}

    def recording_topics(self) -> list[str]:
        """Return all robot and perception topics needed for one demonstration."""
        if not BIMANUAL:
            return list(self._legacy().rosbag_topics)
        robot_topics = []
        for side in ARM_SIDES:
            prefix = bimanual_robot_name(side)
            robot_topics.extend([
                f"/{prefix}_driver/out/joint_state",
                f"/{prefix}_driver/out/joint_torques",
                f"/{prefix}_driver/out/joint_angles",
                f"/{prefix}_driver/out/tool_pose",
                f"/{prefix}_driver/out/finger_position",
                f"/gripper_status_{side}",
            ])
        return robot_topics + [
            "/camera/color/image_raw/compressed",
            "/camera/mask/image_raw/compressed",
            "/tf",
            "/tf_static",
        ]

    def start_recording(self, participant: str, domain: str, skill: str) -> dict[str, Any]:
        key = f"{participant}:{domain}"
        demo_dir = self.participant_domain(participant, domain) / "demos"
        demo_dir.mkdir(exist_ok=True)
        count = len(list(demo_dir.glob(f"{skill_key(skill)}_demo*.bag")))
        if count >= 3:
            raise ApiError(HTTPStatus.CONFLICT, "Maximum of three demonstrations reached.")
        path = demo_dir / f"{skill_key(skill)}_demo_{count + 1}.bag"
        with self._lock:
            if key in self._recordings:
                raise ApiError(HTTPStatus.CONFLICT, "A recording is already active.")
            process = None
            if self.ros_enabled:
                self.robot_action("unlock_arm", arm="both")
                process = subprocess.Popen(["rosbag", "record", "-O", str(path), *self.recording_topics()])
            self._recordings[key] = Recording(process, path)
        self.log(participant, domain, f"Started recording {path.name}")
        return {"recording": True, "file": path.name, "simulated": not self.ros_enabled}

    def stop_recording(self, participant: str, domain: str) -> dict[str, Any]:
        key = f"{participant}:{domain}"
        with self._lock:
            recording = self._recordings.pop(key, None)
        if not recording:
            raise ApiError(HTTPStatus.CONFLICT, "No recording is active.")
        if recording.process:
            recording.process.terminate()
            recording.process.wait(timeout=10)
            self.robot_action("lock_arm", arm="both")
        else:
            recording.path.touch()
        self.log(participant, domain, f"Stopped recording {recording.path.name}")
        return {"recording": False, "file": recording.path.name, "simulated": not self.ros_enabled}


class RequestHandler(SimpleHTTPRequestHandler):
    """Serve the React build and route JSON API requests."""

    service: SkillsService

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[web] {fmt % args}")

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, PUT, POST, DELETE, OPTIONS")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length))
        except json.JSONDecodeError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "Invalid JSON body.") from exc

    def _json(self, value: Any, status: int = HTTPStatus.OK) -> None:
        encoded = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        parts = [unquote(part) for part in parsed.path.split("/") if part]
        try:
            if not parts or parts[0] != "api":
                self._static(parsed.path)
                return
            if len(parts) == 4 and parts[1] == "domains" and parts[3] == "completion-video" and method == "GET":
                self._file(self.service.completion_video(parts[2]))
                return
            if len(parts) == 8 and parts[1] == "participants" and parts[3] == "domains" and parts[5] == "demos" and parts[7] == "final-frame" and method == "GET":
                self._bytes(self.service.final_frame(parts[2], parts[4], parts[6]), "image/png")
                return
            body = self._body() if method in {"POST", "PUT"} else {}
            if parts == ["api", "bootstrap"] and method == "GET":
                self._json(self.service.bootstrap())
            elif len(parts) == 4 and parts[1] == "domains" and parts[3] == "tasks" and method == "GET":
                self._json(self.service.tasks(parts[2]))
            elif len(parts) == 6 and parts[1] == "participants" and parts[3] == "domains" and parts[5] == "skills":
                result = self.service.read_skills(parts[2], parts[4]) if method == "GET" else self.service.save_skills(parts[2], parts[4], body.get("skills"))
                self._json(result)
            elif len(parts) == 6 and parts[1] == "participants" and parts[3] == "domains" and parts[5] == "demos" and method == "GET":
                self._json(self.service.demos(parts[2], parts[4]))
            elif len(parts) == 7 and parts[1] == "participants" and parts[3] == "domains" and parts[5] == "demos":
                if method == "DELETE":
                    self.service.delete_demo(parts[2], parts[4], parts[6]); self._json({"ok": True})
                elif method == "PUT":
                    self.service.set_mapping(parts[2], parts[4], parts[6], str(body.get("object", ""))); self._json({"ok": True})
                else:
                    raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            elif len(parts) == 8 and parts[1] == "participants" and parts[3] == "domains" and parts[5] == "demos" and parts[7] == "final-frame-selection" and method == "POST":
                self._json(self.service.select_from_final_frame(parts[2], parts[4], parts[6], body.get("x"), body.get("y")))
            elif len(parts) == 7 and parts[1] == "participants" and parts[3] == "domains" and parts[5] == "tasks":
                index = int(parts[6])
                result = self.service.recipe(parts[2], parts[4], index) if method == "GET" else self.service.save_recipe(parts[2], parts[4], index, body.get("recipe"))
                self._json(result)
            elif len(parts) == 4 and parts[1] == "domains" and parts[3] == "objects" and method == "GET":
                self._json(self.service.objects(parts[2]))
            elif len(parts) == 4 and parts[1] == "domains" and parts[3] == "definition":
                result = self.service.domain_definition(parts[2]) if method == "GET" else self.service.save_domain_definition(parts[2], body)
                self._json(result)
            elif parts == ["api", "domains"] and method == "POST":
                self._json(self.service.create_domain(str(body.get("name", ""))), HTTPStatus.CREATED)
            elif len(parts) == 3 and parts[1] == "domains" and method == "DELETE":
                self.service.delete_domain(parts[2]); self._json({"ok": True})
            elif len(parts) == 4 and parts[1] == "participants" and parts[3] == "visit-state":
                if method == "GET":
                    self._json(self.service.visit_state(parts[2]))
                elif method == "PUT":
                    self._json(self.service.complete_visit_one_domain(parts[2], str(body.get("domain", ""))))
                else:
                    raise ApiError(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed.")
            elif parts == ["api", "robot", "action"] and method == "POST":
                self._json(self.service.robot_action(str(body.get("action", "")), body.get("value"), body.get("arm")))
            elif parts == ["api", "recordings", "start"] and method == "POST":
                self._json(self.service.start_recording(str(body.get("participant", "")), str(body.get("domain", "")), str(body.get("skill", ""))), HTTPStatus.CREATED)
            elif parts == ["api", "recordings", "stop"] and method == "POST":
                self._json(self.service.stop_recording(str(body.get("participant", "")), str(body.get("domain", ""))))
            else:
                raise ApiError(HTTPStatus.NOT_FOUND, "API route not found.")
        except ApiError as exc:
            self._json({"error": str(exc)}, exc.status)
        except (ValueError, KeyError) as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            print(f"[web] unhandled error: {exc}")
            self._json({"error": "Internal server error."}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _static(self, request_path: str) -> None:
        root = self.service.web_root
        requested = (root / request_path.lstrip("/")).resolve()
        if root.resolve() not in requested.parents and requested != root.resolve():
            raise ApiError(HTTPStatus.FORBIDDEN, "Invalid path.")
        path = requested if requested.is_file() else root / "index.html"
        if not path.exists():
            self._json({"error": "React build not found. Run npm run build in web/."}, HTTPStatus.NOT_FOUND)
            return
        content = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _bytes(self, content: bytes, content_type: str) -> None:
        """Send generated binary content such as a final-frame PNG."""
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _file(self, path: Path) -> None:
        """Stream a completion video with byte-range support for seeking."""
        size = path.stat().st_size
        start, end = 0, size - 1
        range_header = self.headers.get("Range")
        if range_header:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header)
            if not match:
                raise ApiError(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE, "Invalid byte range.")
            if match.group(1):
                start = int(match.group(1))
            if match.group(2):
                end = min(int(match.group(2)), end)
            if start > end or start >= size:
                raise ApiError(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE, "Invalid byte range.")
        length = end - start + 1
        self.send_response(HTTPStatus.PARTIAL_CONTENT if range_header else HTTPStatus.OK)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if range_header:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with path.open("rb") as stream:
            stream.seek(start)
            self.wfile.write(stream.read(length))


def create_server(repo_root: Path, host: str, port: int, ros_enabled: bool = ROS_ACCESSIBLE) -> ThreadingHTTPServer:
    """Create a configured server for production or tests."""
    service = SkillsService(repo_root, ros_enabled=ros_enabled)
    handler = type("ConfiguredRequestHandler", (RequestHandler,), {"service": service})
    return ThreadingHTTPServer((host, port), handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the robotics portfolio interface")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-ros", action="store_true", help="Preview without sending commands to ROS")
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    ros_enabled = ROS_ACCESSIBLE and not args.no_ros
    server = create_server(repo_root, args.host, args.port, ros_enabled=ros_enabled)
    url = f"http://{args.host}:{args.port}"
    print(f"Robotics portfolio interface: {url} (robot commands simulated)")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
