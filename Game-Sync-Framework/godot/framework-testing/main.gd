extends Node2D
## Player side of the factory demo: input and drawing only. The rules and the
## synchronisation are the framework's C++ code, reached through GsfClient.
##
## Command line (after "--"): --host, or --join=IP; --port=N; --name=NAME
## --web[=N] with --host also takes WebSocket players, for a tunnel (port 8910).
## --join=wss://HOST joins through one.

const NetClient := preload("res://client/net_client.gd")
const Bridge := preload("res://client/ws_bridge.gd")
const SERVER_PATH := "res://bin/gsf_server.exe"
const CELL := 28.0
const MAP_SIZE := 128
const WALK_SPEED := 7.0  # tiles per second
const KINDS := ["", "Miner", "Belt", "Assembler", "Chest"]
const COLOURS := [Color.BLACK, Color(0.75, 0.45, 0.2), Color(0.35, 0.35, 0.4),
		Color(0.3, 0.45, 0.75), Color(0.35, 0.6, 0.35)]
const DIRS := [Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0), Vector2(0, -1)]

var client: NetClient
var server_pid := -1
var address := "127.0.0.1"
var port := 7777
var web_port := 0  # 0: no WebSocket players
var bridge: Bridge

var avatar := Vector2(8, 8)
var others := {}  # player id -> smoothed position
var selected := 1
var facing := 0
var _send_timer := 0.0

@onready var menu: Control = $UI/Menu
@onready var name_edit: LineEdit = $UI/Menu/Name
@onready var address_edit: LineEdit = $UI/Menu/Address
@onready var hud: Label = $UI/Hud


func _ready() -> void:
	$UI/Menu/Host.pressed.connect(func() -> void: _start(true))
	$UI/Menu/Join.pressed.connect(func() -> void: _start(false))
	$UI/Menu/Rooms.pressed.connect(func() -> void:
		get_tree().change_scene_to_file("res://rooms/cards.tscn"))
	var options := {}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=")
		options[parts[0]] = parts[1] if parts.size() > 1 else ""
	port = int(options.get("port", port))
	if options.has("web"):
		web_port = int(options.web) if int(options.web) > 0 else 8910
	name_edit.text = options.get("name", "player")
	address_edit.text = options.get("join", address)
	if options.has("host") or options.has("join"):
		_start(options.has("host"))


func _exit_tree() -> void:
	if client:
		client.disconnect_link()
	if bridge:
		bridge.stop()
	if server_pid > 0:
		OS.kill(server_pid)


func _start(host: bool) -> void:
	if host:
		var path := ProjectSettings.globalize_path(SERVER_PATH)
		if not FileAccess.file_exists(path):
			hud.text = "Server not built: %s" % path
			return
		# Its own console, so the host can see the server's log.
		server_pid = OS.create_process(path, ["--port", str(port), "--report"], true)
		address = "127.0.0.1"
		if web_port > 0:
			bridge = Bridge.new()
			if bridge.start(web_port, port) != OK:
				push_warning("Port %d is taken: no WebSocket players" % web_port)
				bridge = null
	else:
		address = address_edit.text.strip_edges()
	client = NetClient.new(name_edit.text)
	if client.connect_to(address, port) != OK:
		hud.text = "Cannot connect to %s:%d" % [address, port]
		client = null
		return
	menu.hide()


func _process(delta: float) -> void:
	if bridge:
		bridge.poll()
	if client == null:
		return
	client.poll(delta)
	var walk := Vector2(
			float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT))
			- float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)),
			float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN))
			- float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)))
	avatar = (avatar + walk.normalized() * WALK_SPEED * delta).clamp(Vector2.ZERO, Vector2.ONE * MAP_SIZE)

	_send_timer += delta
	if client.is_playing() and _send_timer >= 0.05:
		_send_timer = 0.0
		client.sync.set_position(avatar)

	for player: Dictionary in client.sync.get_players():
		if player.id != client.sync.get_player_id() and player.connected:
			var target: Vector2 = client.sync.get_position(player.id)
			var shown: Vector2 = others.get(player.id, target)
			others[player.id] = shown.lerp(target, minf(1.0, delta * 20.0))
	_update_hud()
	queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if client == null:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_1, KEY_2, KEY_3, KEY_4:
				selected = event.physical_keycode - KEY_0
			KEY_R:
				facing = (facing + 1) % 4
			KEY_C:
				var tile := _mouse_tile()
				client.sync.debug_corrupt(tile.x, tile.y)
			KEY_X:
				if client.has_link():
					client.disconnect_link()
				else:
					client.connect_to(address, port)
	elif event is InputEventMouseButton and event.pressed:
		var tile := _mouse_tile()
		if event.button_index == MOUSE_BUTTON_LEFT:
			client.sync.build(tile.x, tile.y, selected, facing)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			client.sync.remove(tile.x, tile.y)


func _camera_offset() -> Vector2:
	return (get_viewport_rect().size / 2.0 - avatar * CELL).round()


func _mouse_tile() -> Vector2i:
	return Vector2i(((get_global_mouse_position() - _camera_offset()) / CELL).floor())


func _update_hud() -> void:
	var sync := client.sync
	var stats: Dictionary = sync.get_stats()
	var states := ["offline", "joining", "playing", "refused", "closed by server"]
	var names := PackedStringArray()
	for player: Dictionary in sync.get_players():
		names.append(player.name + ("" if player.connected else " (away)"))
	hud.text = "\n".join([
		"%s  tick %d  behind %d  unconfirmed %d" % [states[sync.get_state()], sync.get_tick(),
				sync.get_backlog(), stats.get("unconfirmed", 0)],
		"snapshots %d  replays %d  desynced %d  repaired %d" % [stats.get("snapshots", 0),
				stats.get("replays", 0), stats.get("desynced", 0), stats.get("repaired", 0)],
		"players: " + ", ".join(names) + ("   web players: port %d" % web_port if bridge else ""),
		"build: %s %s   [1-4] kind  [R] turn  LMB build  RMB remove" % [KINDS[selected],
				["east", "south", "west", "north"][facing]],
		"WASD walk   [X] drop / restore link   [C] corrupt tile under mouse",
	])


func _draw() -> void:
	if client == null:
		return
	var offset := _camera_offset()
	draw_set_transform(offset)
	var view := Rect2(-offset, get_viewport_rect().size)
	var first := Vector2i((view.position / CELL).floor()).clampi(0, MAP_SIZE)
	var last := Vector2i((view.end / CELL).ceil()).clampi(0, MAP_SIZE)
	var line := Color(1, 1, 1, 0.08)
	for x in range(first.x, last.x + 1):
		draw_line(Vector2(x, first.y) * CELL, Vector2(x, last.y) * CELL, line)
	for y in range(first.y, last.y + 1):
		draw_line(Vector2(first.x, y) * CELL, Vector2(last.x, y) * CELL, line)

	var font := ThemeDB.fallback_font
	for tile: Dictionary in client.sync.get_tiles():
		var origin := Vector2(tile.x, tile.y) * CELL
		var centre := origin + Vector2.ONE * CELL / 2.0
		var forward: Vector2 = DIRS[tile.dir]
		draw_rect(Rect2(origin + Vector2.ONE, Vector2.ONE * (CELL - 2)), COLOURS[tile.kind])
		draw_line(centre, centre + forward * CELL * 0.45, Color.WHITE, 2.0)
		var items: PackedInt32Array = tile.items
		for i in range(0, items.size(), 2):
			var at := centre + forward * (items[i + 1] / 255.0 - 0.5) * CELL
			draw_circle(at, 4.0, Color.ORANGE if items[i] == 0 else Color.CYAN)
		if tile.kind != 2:  # belts show their items instead of a label
			var label: String = KINDS[tile.kind][0]
			if tile.kind >= 3:
				label += " %d/%d" % [tile.stock0, tile.stock1]
			draw_string(font, origin + Vector2(3, 12), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11)

	draw_circle(avatar * CELL, 8.0, Color.YELLOW)
	for player: Dictionary in client.sync.get_players():
		if player.connected and others.has(player.id):
			var at: Vector2 = others[player.id] * CELL
			draw_circle(at, 8.0, Color.DEEP_PINK)
			draw_string(font, at + Vector2(-12, -12), player.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 13)
