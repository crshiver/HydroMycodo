import json
import secrets
import subprocess
import time

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    login_required,
    login_user,
    logout_user,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

from . import config, history, mqtt, state
from .recipes import load_recipes, save_recipe

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config["SQLALCHEMY_DATABASE_URI"] = config.DATABASE_URI
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

sensors = state.sensors


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def _set_password(user):
    generated = not config.ADMIN_PASSWORD
    password = config.ADMIN_PASSWORD or secrets.token_urlsafe(12)
    user.password = generate_password_hash(password)
    db.session.commit()
    if generated:
        print(
            f"Generated admin password for {config.ADMIN_USER}: {password}",
            flush=True,
        )


def init_db():
    with app.app_context():
        db.create_all()
        user = User.query.filter_by(username=config.ADMIN_USER).first()
        if user is None:
            user = User(username=config.ADMIN_USER, password="")
            db.session.add(user)
            db.session.commit()
            _set_password(user)
        else:
            legacy = not user.password.startswith(("scrypt:", "pbkdf2:", "argon2"))
            if legacy or (
                config.ADMIN_PASSWORD
                and not check_password_hash(user.password, config.ADMIN_PASSWORD)
            ):
                _set_password(user)
    history.init_db()


def start_backgrounds():
    from . import local_sensors, pid_control, recipes
    from .camera_ai import start_camera
    from .push_alerts import start_alerts

    if config.ENABLE_MQTT:
        mqtt.start_mqtt()
    if config.ENABLE_LOCAL_SENSORS:
        local_sensors.start_local_sensors()
        recipes.start_recipes()
    if config.ENABLE_PID:
        pid_control.start_pid()
    if config.ENABLE_CAMERA:
        start_camera()
    if config.ENABLE_ALERTS:
        start_alerts()


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "")).first()
        if user and check_password_hash(user.password, request.form.get("password", "")):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Invalid credentials")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        sensors=state.get_sensors(),
        recipes=load_recipes(),
        ota_enabled=config.ENABLE_OTA,
    )


@app.route("/recipes", methods=["GET", "POST"])
@login_required
def recipes():
    if request.method == "POST":
        try:
            save_recipe(
                request.form["name"],
                float(request.form["ph"]),
                float(request.form["ec"]),
                int(request.form["weeks"]),
            )
            flash("Recipe saved!")
        except (KeyError, ValueError):
            flash("Invalid recipe values")
    return render_template("recipes.html", recipes=load_recipes())


@app.route("/graphs")
@login_required
def graphs():
    since = time.time() - 7 * 86400
    readings = history.query(since=since)
    by_topic = {}
    for row in readings:
        if row["numeric"] is None:
            continue
        series = by_topic.setdefault(row["topic"], {"x": [], "y": []})
        series["x"].append(time.strftime("%Y-%m-%d %H:%M", time.localtime(row["ts"])))
        series["y"].append(row["numeric"])
    traces = [
        {"type": "scatter", "mode": "lines", "name": topic, "x": d["x"], "y": d["y"]}
        for topic, d in sorted(by_topic.items())
    ]
    layout = {
        "title": "Sensor history (last 7 days)",
        "paper_bgcolor": "#000",
        "plot_bgcolor": "#111",
        "font": {"color": "#eee"},
    }
    return render_template(
        "graphs.html", graphJSON=json.dumps({"data": traces, "layout": layout})
    )


@app.route("/pid")
@login_required
def pid():
    from .pid_control import describe_controllers

    return render_template("pid.html", controllers=describe_controllers())


@app.route("/api/actuator/<zone>/<device>", methods=["POST"])
@login_required
def actuator(zone, device):
    payload = request.get_json(silent=True) or request.form
    value = str(payload.get("state", "")).lower()
    try:
        published = mqtt.publish_actuator(zone, device, value)
    except ValueError:
        return jsonify({"ok": False, "error": "state must be 'on' or 'off'"}), 400
    if not published:
        return jsonify({"ok": False, "error": "MQTT broker unavailable"}), 503
    return jsonify({"ok": True, "zone": zone, "device": device, "state": value})


if config.ENABLE_OTA:

    @app.route("/update", methods=["POST"])
    @login_required
    def update():
        try:
            result = subprocess.run(
                ["git", "pull", "--ff-only"],
                cwd=config.OTA_REPO_DIR,
                capture_output=True,
                text=True,
                timeout=120,
                check=True,
            )
            flash("Update pulled. Restart the service to apply: " + result.stdout.strip())
        except (subprocess.SubprocessError, OSError) as exc:
            flash(f"Update failed: {exc}")
        return redirect(url_for("dashboard"))
