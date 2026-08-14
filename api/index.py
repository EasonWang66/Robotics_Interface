"""Vercel entrypoint for the portfolio interface API."""

from __future__ import annotations

import sys
from http import HTTPStatus
from pathlib import Path

from flask import Flask, jsonify, request


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "Code"))

from web_backend import ApiError, SkillsService  # noqa: E402


app = Flask(__name__)
service = SkillsService(
    REPO_ROOT,
    ros_enabled=False,
    participant_root=Path("/tmp/robotics-interface-participants"),
)


@app.errorhandler(ApiError)
def api_error(error):
    """Return expected service errors in the same shape as the local API."""
    return jsonify(error=str(error)), error.status


@app.errorhandler(Exception)
def unexpected_error(error):
    """Keep public failures concise while recording details in function logs."""
    app.logger.exception("Unhandled portfolio API error", exc_info=error)
    return jsonify(error="The portfolio demo could not complete that request."), 500


@app.get("/api/bootstrap")
def bootstrap():
    return jsonify(service.bootstrap())


@app.route("/api/participants/<participant>/visit-state", methods=["GET", "PUT"])
def visit_state(participant):
    if request.method == "GET":
        return jsonify(service.visit_state(participant))
    return jsonify(service.complete_visit_one_domain(participant, request.json.get("domain", "")))


@app.route("/api/participants/<participant>/domains/<domain>/skills", methods=["GET", "PUT"])
def skills(participant, domain):
    if request.method == "GET":
        return jsonify(service.read_skills(participant, domain))
    return jsonify(service.save_skills(participant, domain, request.json.get("skills")))


@app.get("/api/participants/<participant>/domains/<domain>/demos")
def demos(participant, domain):
    return jsonify(service.demos(participant, domain))


@app.route("/api/participants/<participant>/domains/<domain>/demos/<demo>", methods=["PUT", "DELETE"])
def demo(participant, domain, demo):
    if request.method == "DELETE":
        service.delete_demo(participant, domain, demo)
    else:
        service.set_mapping(participant, domain, demo, request.json.get("object", ""))
    return jsonify(ok=True)


@app.get("/api/participants/<participant>/domains/<domain>/demos/<demo>/final-frame")
def final_frame(participant, domain, demo):
    return service.final_frame(participant, domain, demo), 200, {"Content-Type": "image/png"}


@app.post("/api/participants/<participant>/domains/<domain>/demos/<demo>/final-frame-selection")
def final_frame_selection(participant, domain, demo):
    body = request.get_json(silent=True) or {}
    return jsonify(service.select_from_final_frame(participant, domain, demo, body.get("x"), body.get("y")))


@app.route("/api/participants/<participant>/domains/<domain>/tasks/<int:index>", methods=["GET", "PUT"])
def recipe(participant, domain, index):
    if request.method == "GET":
        return jsonify(service.recipe(participant, domain, index))
    return jsonify(service.save_recipe(participant, domain, index, request.json.get("recipe")))


@app.get("/api/domains/<domain>/tasks")
def tasks(domain):
    return jsonify(service.tasks(domain))


@app.get("/api/domains/<domain>/objects")
def objects(domain):
    return jsonify(service.objects(domain))


@app.route("/api/domains/<domain>/definition", methods=["GET", "PUT"])
def definition(domain):
    if request.method == "GET":
        return jsonify(service.domain_definition(domain))
    raise ApiError(HTTPStatus.CONFLICT, "Domain editing is disabled in the public portfolio demo.")


@app.post("/api/domains")
def create_domain():
    raise ApiError(HTTPStatus.CONFLICT, "Creating domains is disabled in the public portfolio demo.")


@app.delete("/api/domains/<domain>")
def delete_domain(domain):
    raise ApiError(HTTPStatus.CONFLICT, "Deleting domains is disabled in the public portfolio demo.")


@app.post("/api/robot/action")
def robot_action():
    body = request.get_json(silent=True) or {}
    return jsonify(service.robot_action(body.get("action", ""), body.get("value"), body.get("arm")))


@app.post("/api/recordings/start")
def start_recording():
    body = request.get_json(silent=True) or {}
    return jsonify(service.start_recording(body.get("participant", ""), body.get("domain", ""), body.get("skill", ""))), 201


@app.post("/api/recordings/stop")
def stop_recording():
    body = request.get_json(silent=True) or {}
    return jsonify(service.stop_recording(body.get("participant", ""), body.get("domain", "")))
