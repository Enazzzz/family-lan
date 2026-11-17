#!/usr/bin/env python3
"""Status page for the family Minecraft server.

Anything on the LAN can open it. It only listens on the server's LAN address.
The heat page shows where people have walked. The desk sends chat and runs a
command as the server, by asking the FamilyDesk plugin on this machine.
"""

import json
import os
import shutil
import socket
import sqlite3
import subprocess
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.error
import urllib.request
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BIND = "192.168.0.227"
PORT = 8090
GAME_HOST = "127.0.0.1"
GAME_PORT = 25565
STATE_FILE = Path("/opt/minecraft/plugins/IdleGuard/state.txt")
PLAN_DB = Path("/opt/minecraft/plugins/Plan/database.db")
MODE_FILE = Path("/run/minecraft-power/mode.txt")
BACKUP_DIR = Path("/opt/minecraft/plugins/Backuper/Backups")
CPU_ROOT = Path("/sys/devices/system/cpu")


def write_varint(value: int) -> bytes:
	"""Encode a Minecraft protocol integer."""
	out = bytearray()
	while True:
		byte = value & 0x7F
		value >>= 7
		if value:
			out.append(byte | 0x80)
		else:
			out.append(byte)
			return bytes(out)


def recv_exact(sock: socket.socket, size: int) -> bytes:
	"""Read an exact number of bytes or fail."""
	chunks = []
	got = 0
	while got < size:
		chunk = sock.recv(size - got)
		if not chunk:
			raise ConnectionError("short read")
		chunks.append(chunk)
		got += len(chunk)
	return b"".join(chunks)


def recv_varint(sock: socket.socket) -> int:
	"""Read one Minecraft protocol integer from a socket."""
	value = 0
	shift = 0
	for _ in range(5):
		byte = recv_exact(sock, 1)[0]
		value |= (byte & 0x7F) << shift
		if not byte & 0x80:
			return value
		shift += 7
	raise ValueError("varint too long")


def flatten_text(value: object) -> str:
	"""Turn a Minecraft chat component into plain text."""
	if isinstance(value, str):
		return value
	if isinstance(value, list):
		return "".join(flatten_text(item) for item in value)
	if isinstance(value, dict):
		extra = value.get("extra") or []
		return str(value.get("text") or "") + "".join(flatten_text(item) for item in extra)
	return ""


def server_ping() -> dict | None:
	"""Ask the Java server who is online. A failed ping means the join port did not answer."""
	host = GAME_HOST.encode("utf-8")
	handshake = b"\x00" + write_varint(767) + write_varint(len(host)) + host
	handshake += GAME_PORT.to_bytes(2, "big") + write_varint(1)
	request = write_varint(len(handshake)) + handshake + write_varint(1) + b"\x00"
	try:
		with socket.create_connection((GAME_HOST, GAME_PORT), timeout=2) as sock:
			sock.settimeout(2)
			sock.sendall(request)
			length = recv_varint(sock)
			payload = recv_exact(sock, length)
	except (OSError, ValueError):
		return None
	index = 0
	while index < len(payload) and payload[index] & 0x80:
		index += 1
	index += 1
	text_length = 0
	shift = 0
	while index < len(payload):
		byte = payload[index]
		index += 1
		text_length |= (byte & 0x7F) << shift
		if not byte & 0x80:
			break
		shift += 7
	try:
		return json.loads(payload[index:index + text_length])
	except (json.JSONDecodeError, UnicodeDecodeError):
		return None


def read_pairs(path: Path) -> dict[str, str]:
	"""Read a small key=value file. Missing files come back empty."""
	if not path.exists():
		return {}
	data: dict[str, str] = {}
	try:
		text = path.read_text(encoding="utf-8", errors="replace")
	except OSError:
		return {}
	for line in text.splitlines():
		if "=" not in line:
			continue
		key, value = line.split("=", 1)
		data[key] = value.strip()
	return data


def read_cpu_times() -> tuple[int, int]:
	"""Return total CPU jiffies and idle jiffies from the first /proc/stat line."""
	parts = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0].split()[1:]
	numbers = [int(part) for part in parts]
	idle = numbers[3] + (numbers[4] if len(numbers) > 4 else 0)
	return sum(numbers), idle


class CpuSampler:
	"""Track recent CPU use without delaying a page request."""

	def __init__(self) -> None:
		self._lock = threading.Lock()
		self._last = read_cpu_times()
		self.percent: float | None = None
		thread = threading.Thread(target=self._loop, name="cpu-sample", daemon=True)
		thread.start()

	def _loop(self) -> None:
		"""Sample once a second for as long as the page is running."""
		while True:
			time.sleep(1)
			current = read_cpu_times()
			with self._lock:
				previous = self._last
				self._last = current
				delta = current[0] - previous[0]
				idle = current[1] - previous[1]
				if delta > 0:
					self.percent = max(0.0, min(100.0, round(100 * (delta - idle) / delta, 1)))

	def snapshot(self) -> float | None:
		"""Return the latest CPU percentage."""
		with self._lock:
			return self.percent


SAMPLER = CpuSampler()


def memory() -> dict:
	"""System RAM and swap, in bytes."""
	info: dict[str, int] = {}
	for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
		key, raw = line.split(":", 1)
		info[key] = int(raw.strip().split()[0]) * 1024
	return {
		"total": info.get("MemTotal", 0),
		"available": info.get("MemAvailable", 0),
		"swapTotal": info.get("SwapTotal", 0),
		"swapFree": info.get("SwapFree", 0),
	}


def temperatures() -> list[dict]:
	"""Package and other thermal zones that this machine exposes."""
	found = []
	root = Path("/sys/class/thermal")
	if not root.exists():
		return found
	for zone in sorted(root.glob("thermal_zone*")):
		try:
			kind = (zone / "type").read_text(encoding="utf-8").strip()
			celsius = int((zone / "temp").read_text(encoding="utf-8").strip()) / 1000
		except (OSError, ValueError):
			continue
		found.append({"name": kind, "celsius": round(celsius, 1)})
	return found


def cpu_profile() -> dict:
	"""Governor, frequency, and turbo state across the cores."""
	governors = []
	frequencies = []
	preferences = []
	for cpu in sorted(CPU_ROOT.glob("cpu[0-9]*")):
		freq = cpu / "cpufreq"
		if not freq.exists():
			continue
		try:
			governors.append((freq / "scaling_governor").read_text(encoding="utf-8").strip())
			frequencies.append(int((freq / "scaling_cur_freq").read_text(encoding="utf-8").strip()))
			preference = freq / "energy_performance_preference"
			if preference.exists():
				preferences.append(preference.read_text(encoding="utf-8").strip())
		except (OSError, ValueError):
			continue
	turbo_file = CPU_ROOT / "intel_pstate" / "no_turbo"
	turbo = None
	if turbo_file.exists():
		try:
			turbo = turbo_file.read_text(encoding="utf-8").strip() == "0"
		except OSError:
			turbo = None
	unique = sorted(set(governors))
	return {
		"percent": SAMPLER.snapshot(),
		"cores": os.cpu_count(),
		"mhz": round(sum(frequencies) / len(frequencies) / 1000) if frequencies else None,
		"governor": unique[0] if len(unique) == 1 else ("mixed" if unique else None),
		"preference": preferences[0] if preferences else None,
		"turbo": turbo,
	}


def minecraft_process(service: dict[str, str]) -> dict:
	"""Resident memory and age of the Paper process systemd is supervising."""
	pid = service.get("MainPID", "")
	if not pid.isdigit() or pid == "0":
		return {"rss": None, "ageSeconds": None, "heap": None}
	entry = Path("/proc") / pid
	try:
		command = (entry / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", "replace")
	except OSError:
		return {"rss": None, "ageSeconds": None, "heap": None}
	rss = None
	try:
		for line in (entry / "status").read_text(encoding="utf-8").splitlines():
			if line.startswith("VmRSS:"):
				rss = int(line.split()[1]) * 1024
	except (OSError, ValueError, IndexError):
		rss = None
	age = None
	try:
		start_ticks = int((entry / "stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()[19])
		ticks = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
		uptime = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])
		age = max(0, int(uptime - (start_ticks / ticks)))
	except (OSError, ValueError, IndexError):
		age = None
	heap = None
	for part in command.split():
		if part.startswith("-Xmx"):
			heap = pretty_heap(part[4:])
	return {"rss": rss, "ageSeconds": age, "heap": heap}


def pretty_heap(raw: str) -> str:
	"""Turn a Java -Xmx value such as 6G into something the page can show."""
	if len(raw) > 1 and raw[:-1].isdigit() and raw[-1] in "GgMm":
		unit = "GB" if raw[-1] in "Gg" else "MB"
		return raw[:-1] + " " + unit
	return raw


def service_show() -> dict[str, str]:
	"""Ask systemd whether Minecraft is running, and which process it is."""
	try:
		result = subprocess.run(
			["systemctl", "show", "minecraft", "-p", "ActiveState", "-p", "SubState", "-p", "MainPID"],
			capture_output=True,
			text=True,
			timeout=3,
			check=False,
		)
	except (OSError, subprocess.TimeoutExpired):
		return {}
	data: dict[str, str] = {}
	for line in result.stdout.splitlines():
		if "=" in line:
			key, value = line.split("=", 1)
			data[key] = value
	return data


def backups() -> dict:
	"""Newest local backup, plus how many zip files are being kept."""
	if not BACKUP_DIR.exists():
		return {"count": 0, "name": None, "bytes": None, "ageSeconds": None}
	files = []
	for path in BACKUP_DIR.glob("*.zip"):
		try:
			if path.is_file():
				files.append(path)
		except OSError:
			continue
	def modified(path: Path) -> float:
		"""Backup mtime, or zero if the file disappeared mid-listing."""
		try:
			return path.stat().st_mtime
		except OSError:
			return 0

	files.sort(key=modified, reverse=True)
	if not files:
		return {"count": 0, "name": None, "bytes": None, "ageSeconds": None}
	newest = files[0]
	try:
		stat = newest.stat()
	except OSError:
		return {"count": len(files), "name": None, "bytes": None, "ageSeconds": None}
	return {
		"count": len(files),
		"name": newest.name,
		"bytes": stat.st_size,
		"ageSeconds": max(0, int(time.time() - stat.st_mtime)),
	}


def safe(reader, fallback):
	"""Run a sensor read and keep the page up if that sensor is unavailable."""
	try:
		return reader()
	except (OSError, ValueError):
		return fallback


def week_play() -> list[dict]:
	"""Who played in the last seven days, longest first. A locked database comes back empty."""
	if not PLAN_DB.exists():
		return []
	now_ms = int(time.time() * 1000)
	start = now_ms - 7 * 24 * 60 * 60 * 1000
	uri = "file:" + str(PLAN_DB) + "?mode=ro"
	try:
		connection = sqlite3.connect(uri, uri=True, timeout=1)
		try:
			rows = connection.execute(
				"""
				SELECT u.name,
					SUM(
						MAX(
							0,
							MIN(CASE WHEN s.session_end IS NULL OR s.session_end <= 0 THEN ? ELSE s.session_end END, ?)
							- MAX(s.session_start, ?)
							- COALESCE(s.afk_time, 0)
						)
					) AS played
				FROM plan_sessions AS s
				JOIN plan_users AS u ON u.id = s.user_id
				WHERE s.session_start <= ?
					AND (s.session_end IS NULL OR s.session_end <= 0 OR s.session_end >= ?)
				GROUP BY u.id
				HAVING played > 0
				ORDER BY played DESC
				LIMIT 8
				""",
				(now_ms, now_ms, start, now_ms, start),
			).fetchall()
		finally:
			connection.close()
	except sqlite3.Error:
		return []
	played = []
	for name, millis in rows:
		if not name or not isinstance(millis, (int, float)):
			continue
		played.append({"name": str(name), "seconds": max(0, int(millis // 1000))})
	return played


def collect() -> dict:
	"""Build one snapshot for the status page. A missing sensor becomes null, not an error."""
	try:
		zone = ZoneInfo("America/Los_Angeles")
	except Exception:
		zone = ZoneInfo("UTC")
	now = datetime.now(zone)
	uptime = None
	load: list[float] = []
	try:
		uptime = int(float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0]))
		load = [float(part) for part in Path("/proc/loadavg").read_text(encoding="utf-8").split()[:3]]
	except (OSError, ValueError):
		pass
	ping = ping_cached()
	players = {"online": None, "max": None, "names": [], "version": None, "motd": None, "reachable": False}
	if ping:
		listed = ping.get("players") or {}
		sample = listed.get("sample") or []
		players = {
			"online": listed.get("online"),
			"max": listed.get("max"),
			"names": [str(item.get("name")) for item in sample if isinstance(item, dict) and item.get("name")],
			"version": (ping.get("version") or {}).get("name"),
			"motd": flatten_text(ping.get("description")).strip() or None,
			"reachable": True,
		}
	service = service_show()
	state = read_pairs(STATE_FILE)
	mode = read_pairs(MODE_FILE)
	try:
		disk_usage = shutil.disk_usage("/")
		disk = {"total": disk_usage.total, "free": disk_usage.free}
	except OSError:
		disk = {"total": None, "free": None}
	rules = {key[5:]: value for key, value in state.items() if key.startswith("rule.")}
	state_age = None
	if state.get("updated", "").isdigit():
		state_age = max(0, int(time.time()) - int(state["updated"]))
	# A missed ping should not blank the count while the plugin is still reporting it.
	if not players["reachable"] and state_age is not None and state_age < 20 and state.get("players", "").isdigit():
		players["online"] = int(state["players"])
	return {
		"time": now.strftime("%Y-%m-%d %H:%M:%S %Z"),
		"uptimeSeconds": uptime,
		"load": load,
		"memory": safe(memory, {}),
		"temperatures": safe(temperatures, []),
		"cpu": safe(cpu_profile, {}),
		"power": {"mode": mode.get("mode"), "reason": mode.get("reason")},
		"minecraft": {
			"state": service.get("ActiveState"),
			"detail": service.get("SubState"),
			"process": minecraft_process(service),
			"idle": state.get("idle") == "true" if "idle" in state else None,
			"emptySeconds": int(state["empty_seconds"]) if state.get("empty_seconds", "").lstrip("-").isdigit() else None,
			"emptyLimit": int(state["limit"]) if state.get("limit", "").isdigit() else None,
			"players": players,
			"rules": rules,
			"stateAgeSeconds": state_age,
		},
		"disk": disk,
		"backup": backups(),
		"week": safe(week_play, []),
	}


_CACHE_LOCK = threading.Lock()
_CACHE_VALUE: dict | None = None
_CACHE_AT = 0.0
_PING_LOCK = threading.Lock()
_PING_VALUE: dict | None = None
_PING_AT = 0.0


def ping_cached() -> dict | None:
	"""Reuse a join-port check for ten seconds so refreshes do not open a new connection each time."""
	global _PING_VALUE, _PING_AT
	now = time.monotonic()
	with _PING_LOCK:
		if _PING_AT and now - _PING_AT < 10:
			return _PING_VALUE
	value = server_ping()
	with _PING_LOCK:
		_PING_VALUE = value
		_PING_AT = time.monotonic()
	return value


def collect_cached() -> dict:
	"""Reuse a snapshot for a second so the page and its poll share one read."""
	global _CACHE_VALUE, _CACHE_AT
	now = time.monotonic()
	with _CACHE_LOCK:
		if _CACHE_VALUE is not None and now - _CACHE_AT < 1:
			return _CACHE_VALUE
	value = collect()
	with _CACHE_LOCK:
		_CACHE_VALUE = value
		_CACHE_AT = time.monotonic()
	return value


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- lan-status 5 -->
<title>Family World</title>
<style>
	:root {
		color-scheme: dark;
		--bg: #10140f;
		--card: #1a2118;
		--line: #2c3828;
		--text: #e7f0e2;
		--muted: #9aab96;
		--ok: #9dce8a;
		--rest: #e2c072;
		--down: #e08b7a;
		--bar: #2a3826;
		--fill: #7eae6c;
	}
	* { box-sizing: border-box; }
	body {
		margin: 0;
		background: var(--bg);
		color: var(--text);
		font: 16px/1.45 "Segoe UI", system-ui, sans-serif;
	}
	main { max-width: 980px; margin: 0 auto; padding: 28px 18px 48px; }
	header { display: flex; justify-content: space-between; gap: 16px; align-items: baseline; }
	h1 { font-size: 28px; font-weight: 650; margin: 0; letter-spacing: -0.03em; }
	h2 { font-size: 13px; font-weight: 650; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin: 0 0 12px; }
	#updated { color: var(--muted); font-size: 14px; }
	.banner { margin: 22px 0; padding: 18px 20px; border: 1px solid var(--line); border-radius: 14px; background: var(--card); }
	.banner strong { display: block; font-size: 22px; margin-bottom: 4px; }
	.banner.awake { border-color: #3e5a38; }
	.banner.awake strong { color: var(--ok); }
	.banner.resting strong { color: var(--rest); }
	.banner.down { border-color: #6a3a32; }
	.banner.down strong { color: var(--down); }
	.banner p { margin: 0; color: var(--muted); }
	.rules { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0 0; padding: 0; }
	.rules li { padding: 4px 8px; border: 1px solid var(--line); border-radius: 999px; color: var(--muted); font-size: 13px; }
	.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
	section { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 16px 16px 14px; }
	.stat { font-size: 28px; font-variant-numeric: tabular-nums; letter-spacing: -0.03em; }
	.sub { color: var(--muted); font-size: 14px; margin-top: 4px; }
	.track { height: 8px; background: var(--bar); border-radius: 99px; margin-top: 12px; overflow: hidden; }
	.track span { display: block; height: 100%; width: 0; background: var(--fill); }
	ul { list-style: none; padding: 0; margin: 8px 0 0; }
	li { padding: 2px 0; }
	a { color: var(--ok); }
	footer { margin-top: 18px; color: var(--muted); font-size: 14px; }
	footer a { margin-right: 14px; }
	footer .tools { margin-top: 16px; }
	button.shutdown {
		background: transparent;
		color: var(--down);
		border: 1px solid #6a3a32;
		border-radius: 999px;
		padding: 8px 14px;
		font: inherit;
		cursor: pointer;
	}
	button.shutdown:disabled { opacity: 0.6; cursor: default; }
	#shutdown-note { margin: 8px 0 0; }
	.warn { color: var(--rest); }
</style>
</head>
<body>
<main>
	<header>
		<h1>Family World</h1>
		<div id="updated">__UPDATED__</div>
	</header>
	<div id="banner" class="banner __KIND__"><strong>__TITLE__</strong><p id="banner-text">__TEXT__</p><ul class="rules" id="rules">__RULES__</ul></div>
	<div class="grid">
		<section>
			<h2>Players</h2>
			<div class="stat" id="player-count">__PLAYERS__</div>
			<div class="sub" id="player-sub">__PLAYER_SUB__</div>
			<ul id="player-list"></ul>
		</section>
		<section>
			<h2>This week</h2>
			<div class="stat" id="week">__WEEK__</div>
			<ul id="week-list">__WEEK_LIST__</ul>
		</section>
		<section>
			<h2>Memory</h2>
			<div class="stat" id="ram">__RAM__</div>
			<div class="sub" id="ram-sub">__RAM_SUB__</div>
			<div class="track"><span id="ram-bar" style="width:__RAM_PCT__"></span></div>
		</section>
		<section>
			<h2>Processor</h2>
			<div class="stat" id="cpu">__CPU__</div>
			<div class="sub" id="cpu-sub">__CPU_SUB__</div>
		</section>
		<section>
			<h2>Minecraft</h2>
			<div class="stat" id="game">__GAME__</div>
			<div class="sub" id="game-sub">__GAME_SUB__</div>
		</section>
		<section>
			<h2>Machine</h2>
			<div class="stat" id="uptime">__UPTIME__</div>
			<div class="sub" id="machine-sub">__MACHINE_SUB__</div>
		</section>
		<section>
			<h2>Backups</h2>
			<div class="stat" id="backup">__BACKUP__</div>
			<div class="sub __BACKUP_CLASS__" id="backup-sub">__BACKUP_SUB__</div>
		</section>
	</div>
	<footer>
		<a href="http://192.168.0.227:8100">Map</a>
		<a href="/heat">Heat</a>
		<a href="/desk">Desk</a>
		<a href="http://192.168.0.227:8804">Player history</a>
		<div id="note">__NOTE__</div>
		<div class="tools">
			<button id="shutdown" class="shutdown" type="button">Shut down</button>
			<p id="shutdown-note"></p>
		</div>
	</footer>
</main>
<script>
	const node = (id) => document.getElementById(id);

	function gb(bytes) {
		if (bytes == null) return "—";
		if (bytes < 1073741824) return (bytes / 1048576).toFixed(1) + " MB";
		return (bytes / 1073741824).toFixed(1) + " GB";
	}

	function duration(seconds) {
		if (seconds == null) return "—";
		seconds = Math.max(0, Math.round(seconds));
		const days = Math.floor(seconds / 86400);
		const hours = Math.floor((seconds % 86400) / 3600);
		const minutes = Math.floor((seconds % 3600) / 60);
		if (days) return days + "d " + hours + "h";
		if (hours) return hours + "h " + minutes + "m";
		if (minutes) return minutes + "m";
		return seconds + "s";
	}

	function render(data) {
		const game = data.minecraft || {};
		const people = game.players || {};
		const power = data.power || {};
		const rules = game.rules || {};
		const banner = node("banner");
		let title = "Checking";
		let text = "";
		let kind = "awake";
		const timeRule = rules["world.advance_time"];
		const stale = game.state === "active" && game.stateAgeSeconds != null && game.stateAgeSeconds > 20;
		if (game.state && game.state !== "active") {
			title = "Minecraft is stopped";
			text = "The computer is in the low-power profile.";
			kind = "down";
		} else if (people.reachable === false && game.state !== "active") {
			title = "Join port is not answering";
			text = "The status page is up, but Minecraft is not accepting a connection.";
			kind = "down";
		} else if (game.idle && timeRule && timeRule !== "false") {
			title = "Rest did not pause time";
			text = "The server says it is resting, but time is still advancing.";
			kind = "down";
		} else if (game.idle && power.mode === "deep") {
			title = "Deep rest";
			text = "Time, weather, crops, mob spawning, and fire are paused. Two cores are held at 800 MHz and the other four are off. Joining turns them back on.";
			kind = "resting";
		} else if (game.idle) {
			title = "Resting";
			text = "Time, weather, crops, mob spawning, and fire are paused. The computer is in the low-power profile and still accepts joins.";
			kind = "resting";
		} else if (Number(people.online) > 0) {
			title = "Someone is playing";
			text = power.reason || "The world is running.";
			kind = "awake";
		} else {
			title = "Awake";
			const left = game.emptyLimit != null && game.emptySeconds != null ? game.emptyLimit - game.emptySeconds : null;
			if (left != null && left > 0) text = "Nobody is online. It rests in " + left + "s if it stays empty.";
			else if (left != null) text = "Nobody is online. It rests on the next check.";
			else text = power.reason || "The world is running.";
			kind = "awake";
		}
		if (stale) text = (text ? text + " " : "") + "The idle monitor has not reported recently.";
		banner.className = "banner " + kind;
		banner.querySelector("strong").textContent = title;
		node("banner-text").textContent = text;
		const ruleList = node("rules");
		ruleList.replaceChildren();
		const chips = [
			["world.advance_time", "Time", {true: "moving", false: "paused"}],
			["world.advance_weather", "Weather", {true: "changing", false: "paused"}],
			["world.spawn_mobs", "Mob spawning", {true: "on", false: "off"}],
			["world.random_tick_speed", "Crop ticks", null],
			["world.fire_spread_radius_around_player", "Fire spread", null]
		];
		for (const [key, label, words] of chips) {
			if (!(key in rules)) continue;
			const item = document.createElement("li");
			const value = rules[key];
			item.textContent = label + " " + (words ? (words[value] || value) : value);
			ruleList.appendChild(item);
		}

		node("player-count").textContent = people.online == null ? "—" : String(people.online);
		node("player-sub").textContent = people.reachable ? (people.version || "Join port is answering") : "Join port is not answering";
		const list = node("player-list");
		list.replaceChildren();
		const names = people.names || [];
		if (!names.length) {
			const item = document.createElement("li");
			item.textContent = Number(people.online) > 0 ? "Names hidden by the server" : "Nobody online";
			list.appendChild(item);
		} else {
			for (const name of names) {
				const item = document.createElement("li");
				item.textContent = name;
				list.appendChild(item);
			}
		}

		const week = data.week || [];
		const weekTotal = week.reduce((sum, person) => sum + (person.seconds || 0), 0);
		node("week").textContent = week.length ? duration(weekTotal) : "No one yet";
		const weekList = node("week-list");
		weekList.replaceChildren();
		if (!week.length) {
			const item = document.createElement("li");
			item.textContent = "No sessions this week";
			weekList.appendChild(item);
		} else {
			for (const person of week) {
				const item = document.createElement("li");
				item.textContent = person.name + " · " + duration(person.seconds);
				weekList.appendChild(item);
			}
		}

		const memory = data.memory || {};
		const used = Math.max(0, (memory.total || 0) - (memory.available || 0));
		node("ram").textContent = gb(used);
		const swapUsed = Math.max(0, (memory.swapTotal || 0) - (memory.swapFree || 0));
		const heap = game.process && game.process.heap ? " / " + game.process.heap : "";
		node("ram-sub").textContent = gb(memory.available) + " available · Java " + gb(game.process && game.process.rss) + heap + (swapUsed ? " · swap " + gb(swapUsed) : "");
		node("ram-bar").style.width = memory.total ? Math.min(100, used / memory.total * 100).toFixed(1) + "%" : "0%";

		const cpu = data.cpu || {};
		node("cpu").textContent = cpu.percent == null ? "—" : cpu.percent.toFixed(1) + "%";
		const temps = (data.temperatures || []).filter((item) => item.name === "x86_pkg_temp");
		const temp = temps.length ? temps[0].celsius + "°C · " : "";
		const turbo = cpu.turbo == null ? "" : (cpu.turbo ? " · turbo on" : " · turbo off");
		node("cpu-sub").textContent = temp + (cpu.mhz == null ? "" : cpu.mhz + " MHz · ") + (cpu.governor || "governor unknown") + turbo;

		node("game").textContent = game.idle ? "Time paused" : (game.state === "active" ? "Running" : (game.state || "—"));
		const motd = people.motd ? people.motd.replace(/\\s*\\n\\s*/g, " · ") + " · " : "";
		node("game-sub").textContent = motd + "process up " + duration(game.process && game.process.ageSeconds);

		node("uptime").textContent = duration(data.uptimeSeconds);
		const load = (data.load || []).map((value) => value.toFixed(2)).join("  ");
		const disk = data.disk || {};
		node("machine-sub").textContent = "load " + (load || "—") + " · disk free " + gb(disk.free) + " of " + gb(disk.total);

		const backup = data.backup || {};
		node("backup").textContent = backup.ageSeconds == null ? "None" : duration(backup.ageSeconds) + " ago";
		const backupSub = node("backup-sub");
		backupSub.textContent = backup.name ? backup.name + " · " + gb(backup.bytes) + " · " + backup.count + " kept" : "No backup zip yet";
		backupSub.className = backup.ageSeconds != null && backup.ageSeconds > 5400 ? "sub warn" : "sub";
		node("note").textContent = "The computer stays on while resting so a PS5 can still join. Shut down saves the world first, then turns the computer off.";
		node("updated").textContent = "Updated " + data.time;
	}

	let busy = false;
	async function refresh() {
		if (busy) return;
		busy = true;
		try {
			const response = await fetch("/api/status", {cache: "no-store"});
			if (!response.ok) throw new Error("status " + response.status);
			render(await response.json());
		} catch (error) {
			node("updated").textContent = "Can't reach the status service";
		} finally {
			busy = false;
		}
	}
	const boot = /*BOOT*/null;
	if (boot) render(boot);
	refresh();
	setInterval(refresh, 3000);

	node("shutdown").addEventListener("click", async () => {
		const button = node("shutdown");
		const note = node("shutdown-note");
		if (button.dataset.armed !== "yes") {
			button.dataset.armed = "yes";
			button.textContent = "Yes, turn it off";
			note.textContent = "This saves the world, stops Minecraft, and turns the computer off. Anyone playing will be disconnected. Click the button again.";
			return;
		}
		button.disabled = true;
		note.textContent = "Saving the world, then turning the computer off.";
		try {
			const response = await fetch("/api/shutdown", {method: "POST", body: "poweroff"});
			if (!response.ok) throw new Error("refused");
		} catch (error) {
			button.disabled = false;
			button.dataset.armed = "yes";
			note.textContent = "The shutdown did not start. Click the button again.";
		}
	});
</script>
</body>
</html>
"""


DESK = "http://127.0.0.1:8094"

HEAT_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Where people walk</title>
<style>
	:root { color-scheme: dark; --bg: #10140f; --card: #1a2118; --line: #2c3828; --text: #e7f0e2; --muted: #9aab96; --ok: #9dce8a; }
	* { box-sizing: border-box; }
	body { margin: 0; background: var(--bg); color: var(--text); font: 16px/1.45 "Segoe UI", system-ui, sans-serif; }
	main { max-width: 1100px; margin: 0 auto; padding: 22px 16px 40px; }
	header { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; flex-wrap: wrap; }
	h1 { font-size: 26px; margin: 0; letter-spacing: -0.03em; }
	a { color: var(--ok); }
	p { color: var(--muted); }
	.row { display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0; }
	button { background: var(--card); color: var(--text); border: 1px solid var(--line); border-radius: 999px; padding: 8px 14px; font: inherit; cursor: pointer; }
	button.on { border-color: var(--ok); color: var(--ok); }
	.frame { background: #0c100c; border: 1px solid var(--line); border-radius: 14px; overflow: hidden; touch-action: none; }
	canvas { width: 100%; height: 70vh; display: block; }
</style>
</head>
<body>
<main>
	<header>
		<h1>Where people walk</h1>
		<a href="/">Family World</a>
	</header>
	<p id="note">The world map sits underneath. Each bright square is a chunk people have moved through, and the totals keep adding.</p>
	<div class="row" id="worlds"></div>
	<div class="row">
		<button id="fit" type="button">Fit</button>
		<span id="meta"></span>
	</div>
	<div class="frame"><canvas id="map"></canvas></div>
</main>
<script>
	const canvas = document.getElementById("map");
	const ctx = canvas.getContext("2d");
	const labels = {world: "Overworld", world_nether: "Nether", world_the_end: "End"};
	// Heat uses the Bukkit world name. BlueMap's nether folder has an extra "the".
	const mapIds = {world_nether: "world_the_nether"};
	let worlds = {};
	let current = "world";
	let cells = [];
	let scale = 8;
	let originX = 0;
	let originY = 0;

	function label(name) {
		return labels[name] || name;
	}

	function resize() {
		const frame = canvas.parentElement.getBoundingClientRect();
		canvas.width = Math.max(320, Math.floor(frame.width));
		canvas.height = Math.max(280, Math.floor(frame.height));
		draw();
	}

	const tiles = new Map();

	function color(amount, max) {
		const t = Math.log(amount + 1) / Math.log(max + 1);
		const red = Math.round(40 + t * 215);
		const green = Math.round(20 + t * 40);
		const blue = Math.round(16);
		const alpha = 0.28 + t * 0.5;
		return "rgba(" + red + "," + green + "," + blue + "," + alpha.toFixed(3) + ")";
	}

	// BlueMap lowres pictures. Lod 1 is 500 blocks across, and each step coarser multiplies by 5.
	function blocksPerTile(lod) {
		return 500 * Math.pow(5, lod - 1);
	}

	function chooseLod() {
		let chosen = 1;
		for (let lod = 1; lod <= 3; lod++) {
			chosen = lod;
			if (blocksPerTile(lod) / 16 * scale >= 180) break;
		}
		return chosen;
	}

	function tileImage(lod, tileX, tileZ) {
		const key = current + "/" + lod + "/" + tileX + "/" + tileZ;
		const cached = tiles.get(key);
		if (cached) return cached;
		const image = new Image();
		const entry = {image: image, ready: false, failed: false};
		image.onload = () => {
			entry.ready = true;
			draw();
		};
		image.onerror = () => {
			entry.failed = true;
		};
		const mapName = mapIds[current] || current;
		image.src = location.protocol + "//" + location.hostname + ":8100/maps/" + mapName + "/tiles/" + lod + "/x" + tileX + "/z" + tileZ + ".png";
		tiles.set(key, entry);
		return entry;
	}

	function drawMap() {
		const lod = chooseLod();
		const blocks = blocksPerTile(lod);
		const chunks = blocks / 16;
		const left = originX - canvas.width / 2 / scale;
		const right = originX + canvas.width / 2 / scale;
		const top = originY - canvas.height / 2 / scale;
		const bottom = originY + canvas.height / 2 / scale;
		const minX = Math.floor(left * 16 / blocks) - 1;
		const maxX = Math.floor(right * 16 / blocks) + 1;
		const minZ = Math.floor(top * 16 / blocks) - 1;
		const maxZ = Math.floor(bottom * 16 / blocks) + 1;
		for (let tileX = minX; tileX <= maxX; tileX++) {
			for (let tileZ = minZ; tileZ <= maxZ; tileZ++) {
				const entry = tileImage(lod, tileX, tileZ);
				if (!entry.ready) continue;
				const px = (tileX * chunks - originX) * scale + canvas.width / 2;
				const py = (tileZ * chunks - originY) * scale + canvas.height / 2;
				const size = chunks * scale;
				// BlueMap packs the color map in the top square and a height map underneath.
				const image = entry.image;
				const edge = image.naturalWidth || image.width;
				ctx.drawImage(image, 0, 0, edge, edge, px, py, size + 1, size + 1);
			}
		}
	}

	function draw() {
		ctx.fillStyle = "#0c100c";
		ctx.fillRect(0, 0, canvas.width, canvas.height);
		drawMap();
		if (!cells.length) {
			ctx.fillStyle = "#e7f0e2";
			ctx.font = "16px Segoe UI, system-ui, sans-serif";
			ctx.fillText("No walks recorded in this world yet.", 24, 40);
			return;
		}
		let max = 1;
		for (const cell of cells) if (cell[2] > max) max = cell[2];
		for (const cell of cells) {
			const px = (cell[0] - originX) * scale + canvas.width / 2;
			const py = (cell[1] - originY) * scale + canvas.height / 2;
			const size = Math.max(1, scale - 1);
			if (px < -size || py < -size || px > canvas.width || py > canvas.height) continue;
			ctx.fillStyle = color(cell[2], max);
			ctx.fillRect(px, py, size, size);
		}
	}

	function fit() {
		if (!cells.length) {
			originX = 0;
			originY = 0;
			scale = 8;
			draw();
			return;
		}
		let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
		for (const cell of cells) {
			minX = Math.min(minX, cell[0]);
			maxX = Math.max(maxX, cell[0]);
			minZ = Math.min(minZ, cell[1]);
			maxZ = Math.max(maxZ, cell[1]);
		}
		originX = (minX + maxX) / 2;
		originY = (minZ + maxZ) / 2;
		const span = Math.max(maxX - minX + 1, maxZ - minZ + 1, 1);
		scale = Math.max(2, Math.min(canvas.width, canvas.height) / (span + 4));
		draw();
	}

	function show(name) {
		current = name;
		cells = worlds[name] || [];
		let total = 0;
		for (const cell of cells) total += cell[2];
		document.getElementById("meta").textContent = cells.length
			? cells.length + " chunks, " + total + " steps"
			: "";
		for (const button of document.querySelectorAll("#worlds button")) {
			button.className = button.dataset.world === name ? "on" : "";
		}
		fit();
	}

	function worldsButtons() {
		const row = document.getElementById("worlds");
		row.replaceChildren();
		const names = Object.keys(worlds);
		if (!names.length) {
			document.getElementById("note").textContent = "No walks recorded yet. It fills in as people move, and the totals stay.";
			cells = [];
			draw();
			return;
		}
		if (!worlds[current]) current = names.includes("world") ? "world" : names[0];
		for (const name of names) {
			const button = document.createElement("button");
			button.type = "button";
			button.dataset.world = name;
			button.textContent = label(name);
			button.addEventListener("click", () => show(name));
			row.appendChild(button);
		}
		show(current);
	}

	async function load() {
		try {
			const response = await fetch("/api/heat", {cache: "no-store"});
			const data = await response.json();
			if (data.text && !data.worlds) {
				document.getElementById("note").textContent = data.text;
				return;
			}
			worlds = data.worlds || {};
			worldsButtons();
		} catch (error) {
			document.getElementById("note").textContent = "The heatmap could not be loaded.";
		}
	}

	let drag = null;
	canvas.addEventListener("pointerdown", (event) => {
		drag = {x: event.clientX, y: event.clientY, ox: originX, oy: originY};
		canvas.setPointerCapture(event.pointerId);
	});
	canvas.addEventListener("pointermove", (event) => {
		if (!drag) return;
		originX = drag.ox - (event.clientX - drag.x) / scale;
		originY = drag.oy - (event.clientY - drag.y) / scale;
		draw();
	});
	canvas.addEventListener("pointerup", () => { drag = null; });
	canvas.addEventListener("pointercancel", () => { drag = null; });
	canvas.addEventListener("wheel", (event) => {
		event.preventDefault();
		scale = Math.max(1, Math.min(48, scale * (event.deltaY < 0 ? 1.15 : 0.87)));
		draw();
	}, {passive: false});
	document.getElementById("fit").addEventListener("click", fit);
	window.addEventListener("resize", resize);
	resize();
	load();
	setInterval(load, 20000);
</script>
</body>
</html>
"""

DESK_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>House desk</title>
<style>
	:root { color-scheme: dark; --bg: #10140f; --card: #1a2118; --line: #2c3828; --text: #e7f0e2; --muted: #9aab96; --ok: #9dce8a; }
	* { box-sizing: border-box; }
	body { margin: 0; background: var(--bg); color: var(--text); font: 16px/1.45 "Segoe UI", system-ui, sans-serif; }
	main { max-width: 760px; margin: 0 auto; padding: 22px 16px 40px; }
	header { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; }
	h1 { font-size: 26px; margin: 0; letter-spacing: -0.03em; }
	h2 { font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin: 22px 0 8px; }
	a { color: var(--ok); }
	p { color: var(--muted); }
	form { display: flex; gap: 8px; }
	input, textarea { flex: 1; background: var(--card); color: var(--text); border: 1px solid var(--line); border-radius: 12px; padding: 10px 12px; font: inherit; }
	textarea { min-height: 74px; resize: vertical; }
	button { background: transparent; color: var(--ok); border: 1px solid #3e5a38; border-radius: 999px; padding: 8px 14px; font: inherit; cursor: pointer; }
	pre { white-space: pre-wrap; background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px; min-height: 48px; margin: 10px 0 0; }
</style>
</head>
<body>
<main>
	<header>
		<h1>House desk</h1>
		<a href="/">Family World</a>
	</header>
	<p>A chat line shows up in the world as House. A command runs as the server, so it can change the world.</p>
	<h2>Chat</h2>
	<form id="chat-form">
		<textarea id="chat" maxlength="256" placeholder="Message everyone in the world"></textarea>
		<button type="submit">Send</button>
	</form>
	<pre id="chat-out"></pre>
	<h2>Command</h2>
	<form id="command-form">
		<input id="command" maxlength="512" placeholder="time set day" autocomplete="off" spellcheck="false">
		<button type="submit">Run</button>
	</form>
	<pre id="command-out"></pre>
	<h2>Second controller</h2>
	<p>The other splitscreen player joins under this name, with a dot in front. It applies the next time that controller connects. UnicornKiddy stays the same player.</p>
	<form id="guest-form">
		<input id="guest" maxlength="16" placeholder="UnicornKiddy" autocomplete="off" spellcheck="false">
		<button type="submit">Save</button>
	</form>
	<pre id="guest-out"></pre>
</main>
<script>
	async function send(path, body, output) {
		output.textContent = "Sending…";
		try {
			const response = await fetch(path, {method: "POST", body});
			const data = await response.json();
			output.textContent = data.text || "Done.";
		} catch (error) {
			output.textContent = "The desk did not answer.";
		}
	}
	document.getElementById("chat-form").addEventListener("submit", (event) => {
		event.preventDefault();
		const box = document.getElementById("chat");
		send("/api/chat", box.value, document.getElementById("chat-out"));
		box.value = "";
	});
	document.getElementById("command-form").addEventListener("submit", (event) => {
		event.preventDefault();
		const box = document.getElementById("command");
		send("/api/command", box.value, document.getElementById("command-out"));
	});
	const guest = document.getElementById("guest");
	fetch("/api/splitscreen").then((response) => response.json()).then((data) => {
		if (data.name) {
			guest.value = data.name;
		}
	}).catch(() => {});
	document.getElementById("guest-form").addEventListener("submit", (event) => {
		event.preventDefault();
		send("/api/splitscreen", guest.value, document.getElementById("guest-out"));
	});
</script>
</body>
</html>
"""


def desk_request(path: str, body: bytes | None, method: str) -> tuple[int, bytes]:
	"""Ask the FamilyDesk plugin on this machine. A failure means it is not up."""
	request = urllib.request.Request(DESK + path, data=body, method=method)
	try:
		with urllib.request.urlopen(request, timeout=12) as response:
			return response.status, response.read()
	except urllib.error.HTTPError as error:
		return error.code, error.read()
	except OSError:
		return 503, json.dumps({"ok": False, "text": "The desk is not running."}).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
	"""Serve the pages, the status snapshot, the heatmap, the desk, and shutdown."""

	def do_GET(self) -> None:
		"""Return a page, the snapshot, the heatmap, or a short not-found."""
		path = urlparse(self.path).path
		if path == "/":
			self.respond(200, "text/html; charset=utf-8", render_page())
			return
		if path == "/heat":
			self.respond(200, "text/html; charset=utf-8", HEAT_PAGE.encode("utf-8"))
			return
		if path == "/desk":
			self.respond(200, "text/html; charset=utf-8", DESK_PAGE.encode("utf-8"))
			return
		if path == "/api/heat":
			code, body = desk_request("/heat", None, "GET")
			self.respond(code, "application/json", body)
			return
		if path == "/api/splitscreen":
			code, body = desk_request("/splitscreen", None, "GET")
			self.respond(code, "application/json", body)
			return
		if path == "/api/status":
			try:
				body = json.dumps(collect_cached()).encode("utf-8")
			except Exception as error:
				body = json.dumps({"error": str(error)}).encode("utf-8")
				self.respond(500, "application/json", body)
				return
			self.respond(200, "application/json", body)
			return
		self.respond(404, "text/plain; charset=utf-8", b"not found")

	def do_POST(self) -> None:
		"""Pass chat and commands to the desk, or ask for a shutdown."""
		path = urlparse(self.path).path
		if path in {"/api/chat", "/api/command", "/api/splitscreen"}:
			length = int(self.headers.get("Content-Length", "0") or "0")
			if length < 0 or length > 2000:
				self.respond(400, "application/json", b'{"ok":false,"text":"That was too long."}')
				return
			body = self.rfile.read(length)
			upstream = {"/api/chat": "/chat", "/api/command": "/command", "/api/splitscreen": "/splitscreen"}[path]
			code, reply = desk_request(upstream, body, "POST")
			self.respond(code, "application/json", reply)
			return
		if path != "/api/shutdown":
			self.respond(405, "text/plain; charset=utf-8", b"not found")
			return
		length = int(self.headers.get("Content-Length", "0") or "0")
		body = self.rfile.read(min(length, 32)).decode("utf-8", "replace").strip()
		if body not in {"poweroff", "check"}:
			self.respond(400, "text/plain; charset=utf-8", b"unknown request")
			return
		request = Path("/run/lan-status/shutdown-request")
		temporary = request.with_suffix(".tmp")
		temporary.write_text(body + "\n", encoding="utf-8")
		temporary.chmod(0o644)
		temporary.replace(request)
		self.respond(202, "application/json", b'{"ok":true}')

	def respond(self, code: int, content_type: str, body: bytes) -> None:
		"""Send one complete response."""
		self.send_response(code)
		self.send_header("Content-Type", content_type)
		self.send_header("Content-Length", str(len(body)))
		self.send_header("Cache-Control", "no-store")
		self.end_headers()
		self.wfile.write(body)

	def log_message(self, format: str, *args: object) -> None:
		"""Keep the journal quiet. The page polls every few seconds."""
		return


def html_escape(value: object) -> str:
	"""Escape text that is placed into the status page."""
	text = "" if value is None else str(value)
	return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def human_bytes(value: object) -> str:
	"""Format a byte count the same way the page script does."""
	if not isinstance(value, (int, float)):
		return "—"
	if value < 1073741824:
		return f"{value / 1048576:.1f} MB"
	return f"{value / 1073741824:.1f} GB"


def human_age(seconds: object) -> str:
	"""Format a duration the same way the page script does."""
	if not isinstance(seconds, (int, float)):
		return "—"
	whole = max(0, int(seconds))
	days, rest = divmod(whole, 86400)
	hours, rest = divmod(rest, 3600)
	minutes, _ = divmod(rest, 60)
	if days:
		return f"{days}d {hours}h"
	if hours:
		return f"{hours}h {minutes}m"
	if minutes:
		return f"{minutes}m"
	return f"{whole}s"


def first_paint(data: dict) -> dict[str, str]:
	"""The visible text for the HTML, before the browser script runs."""
	game = data.get("minecraft") or {}
	people = game.get("players") or {}
	power = data.get("power") or {}
	rules = game.get("rules") or {}
	memory = data.get("memory") or {}
	cpu = data.get("cpu") or {}
	disk = data.get("disk") or {}
	backup = data.get("backup") or {}
	week = data.get("week") or []
	process = game.get("process") or {}
	time_rule = rules.get("world.advance_time")
	kind = "awake"
	title = "Checking"
	text = ""
	if game.get("state") and game.get("state") != "active":
		kind, title, text = "down", "Minecraft is stopped", "The computer is in the low-power profile."
	elif people.get("reachable") is False and game.get("state") != "active":
		kind, title = "down", "Join port is not answering"
		text = "The status page is up, but Minecraft is not accepting a connection."
	elif game.get("idle") and time_rule and time_rule != "false":
		kind, title = "down", "Rest did not pause time"
		text = "The server says it is resting, but time is still advancing."
	elif game.get("idle") and power.get("mode") == "deep":
		kind, title = "resting", "Deep rest"
		text = "Time, weather, crops, mob spawning, and fire are paused. Two cores are held at 800 MHz and the other four are off. Joining turns them back on."
	elif game.get("idle"):
		kind, title = "resting", "Resting"
		text = "Time, weather, crops, mob spawning, and fire are paused. The computer is in the low-power profile and still accepts joins."
	elif isinstance(people.get("online"), int) and people["online"] > 0:
		kind, title = "awake", "Someone is playing"
		text = power.get("reason") or "The world is running."
	else:
		limit = game.get("emptyLimit")
		elapsed = game.get("emptySeconds")
		left = None if limit is None or elapsed is None else limit - elapsed
		if left is not None and left > 0:
			text = f"Nobody is online. It rests in {left}s if it stays empty."
		elif left is not None:
			text = "Nobody is online. It rests on the next check."
		else:
			text = power.get("reason") or "The world is running."
		title = "Awake"
	if game.get("state") == "active" and isinstance(game.get("stateAgeSeconds"), int) and game["stateAgeSeconds"] > 20:
		text = (text + " " if text else "") + "The idle monitor has not reported recently."
	chips = [
		("world.advance_time", "Time", {"true": "moving", "false": "paused"}),
		("world.advance_weather", "Weather", {"true": "changing", "false": "paused"}),
		("world.spawn_mobs", "Mob spawning", {"true": "on", "false": "off"}),
		("world.random_tick_speed", "Crop ticks", None),
		("world.fire_spread_radius_around_player", "Fire spread", None),
	]
	rule_html = []
	for key, label, words in chips:
		if key not in rules:
			continue
		shown = words.get(str(rules[key]), rules[key]) if words else rules[key]
		rule_html.append("<li>" + html_escape(f"{label} {shown}") + "</li>")
	used = 0
	total = memory.get("total") or 0
	available = memory.get("available") or 0
	if isinstance(total, int) and isinstance(available, int):
		used = max(0, total - available)
	pct = f"{min(100, used / total * 100):.1f}%" if total else "0%"
	temps = [item for item in data.get("temperatures") or [] if item.get("name") == "x86_pkg_temp"]
	temp = f"{temps[0]['celsius']}°C · " if temps else ""
	turbo = "" if cpu.get("turbo") is None else (" · turbo on" if cpu.get("turbo") else " · turbo off")
	mhz = "" if cpu.get("mhz") is None else f"{cpu['mhz']} MHz · "
	cpu_sub = temp + mhz + (cpu.get("governor") or "governor unknown") + turbo
	swap_used = 0
	if isinstance(memory.get("swapTotal"), int) and isinstance(memory.get("swapFree"), int):
		swap_used = max(0, memory["swapTotal"] - memory["swapFree"])
	heap = f" / {process['heap']}" if process.get("heap") else ""
	ram_sub = human_bytes(available) + " available · Java " + human_bytes(process.get("rss")) + heap
	if swap_used:
		ram_sub += " · swap " + human_bytes(swap_used)
	load = "  ".join(f"{value:.2f}" for value in data.get("load") or [])
	backup_sub = "No backup zip yet"
	if backup.get("name"):
		backup_sub = f"{backup['name']} · {human_bytes(backup.get('bytes'))} · {backup.get('count')} kept"
	week_seconds = sum(item.get("seconds") or 0 for item in week if isinstance(item, dict))
	week_list = []
	for item in week:
		if not isinstance(item, dict):
			continue
		week_list.append("<li>" + html_escape(str(item.get("name") or "Someone") + " · " + human_age(item.get("seconds"))) + "</li>")
	if not week_list:
		week_list.append("<li>No sessions this week</li>")
	return {
		"__KIND__": kind if kind in {"awake", "resting", "down"} else "awake",
		"__TITLE__": html_escape(title),
		"__TEXT__": html_escape(text),
		"__RULES__": "".join(rule_html),
		"__UPDATED__": html_escape("Updated " + str(data.get("time") or "")),
		"__PLAYERS__": html_escape("—" if people.get("online") is None else people.get("online")),
		"__PLAYER_SUB__": html_escape(people.get("version") or ("Join port is answering" if people.get("reachable") else "Join port is not answering")),
		"__RAM__": html_escape(human_bytes(used)),
		"__RAM_SUB__": html_escape(ram_sub),
		"__RAM_PCT__": pct,
		"__CPU__": html_escape("—" if cpu.get("percent") is None else f"{cpu['percent']:.1f}%"),
		"__CPU_SUB__": html_escape(cpu_sub),
		"__GAME__": html_escape("Time paused" if game.get("idle") else ("Running" if game.get("state") == "active" else (game.get("state") or "—"))),
		"__GAME_SUB__": html_escape(((people.get("motd") or "").replace("\n", " · ").strip() + (" · " if people.get("motd") else "")) + "process up " + human_age(process.get("ageSeconds"))),
		"__UPTIME__": html_escape(human_age(data.get("uptimeSeconds"))),
		"__MACHINE_SUB__": html_escape("load " + (load or "—") + " · disk free " + human_bytes(disk.get("free")) + " of " + human_bytes(disk.get("total"))),
		"__BACKUP__": html_escape("None" if backup.get("ageSeconds") is None else human_age(backup.get("ageSeconds")) + " ago"),
		"__BACKUP_CLASS__": "warn" if isinstance(backup.get("ageSeconds"), int) and backup["ageSeconds"] > 5400 else "",
		"__BACKUP_SUB__": html_escape(backup_sub),
		"__WEEK__": html_escape("No one yet" if not week else human_age(week_seconds)),
		"__WEEK_LIST__": "".join(week_list),
		"__NOTE__": html_escape("The computer stays on while resting so a PS5 can still join. Shut down saves the world first, then turns the computer off."),
	}


def render_page() -> bytes:
	"""Fill the page with the current snapshot so the first paint is not blank."""
	try:
		data = collect_cached()
	except Exception as error:
		data = {"error": str(error)}
	page = PAGE
	for token, value in first_paint(data).items():
		page = page.replace(token, value)
	payload = json.dumps(data, separators=(",", ":"))
	payload = payload.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
	return page.replace("/*BOOT*/null", payload).encode("utf-8")


def serve() -> None:
	"""Listen on the LAN address, waiting through boot until that address exists."""
	last_error: OSError | None = None
	for _ in range(60):
		try:
			server = ThreadingHTTPServer((BIND, PORT), Handler)
			break
		except OSError as error:
			last_error = error
			time.sleep(1)
	else:
		raise SystemExit(f"could not listen on {BIND}:{PORT}: {last_error}")
	print(f"listening on http://{BIND}:{PORT}", flush=True)
	server.serve_forever()


if __name__ == "__main__":
	serve()
