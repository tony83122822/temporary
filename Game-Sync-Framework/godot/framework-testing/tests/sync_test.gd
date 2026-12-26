extends SceneTree
## End-to-end check: the real C++ dedicated server and real GDExtension clients.
## Run: godot --headless --path framework-testing -s res://tests/sync_test.gd

const NetClient := preload("res://client/net_client.gd")
const PORT := 17777
const MINER := 1
const BELT := 2
const CHEST := 4
const EAST := 0

var failures := 0
var clients: Array = []
var server_pid := -1
var errors := ErrorCounter.new()


## Collects engine and script errors and warnings, so that one which happens
## not to break a check still fails the run.
class ErrorCounter extends Logger:
	var seen: Array[String] = []
	var _lock := Mutex.new()  # errors can come from any thread

	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, _error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		_lock.lock()
		seen.append("%s:%d %s: %s %s" % [file, line, function, code, rationale])
		_lock.unlock()


func _initialize() -> void:
	OS.add_logger(errors)
	Engine.max_fps = 120
	create_timer(80.0).timeout.connect(func() -> void:
		printerr("FAIL: test timed out")
		_finish(2))
	_run()


func _run() -> void:
	await process_frame
	server_pid = OS.create_process(ProjectSettings.globalize_path("res://bin/gsf_server.exe"),
			["--port", str(PORT), "--bind", "127.0.0.1", "--players", "2", "--seconds", "90"])
	check(server_pid > 0, "server starts")

	var ann := _make("ann")
	ann.connect_to("127.0.0.1", PORT)
	check(await _pump(5.0, ann.is_playing), "first player joins")
	ann.sync.build(2, 3, MINER, EAST)
	ann.sync.build(3, 3, BELT, EAST)
	ann.sync.build(4, 3, CHEST, EAST)
	check(await _pump(8.0, func() -> bool: return _tile(ann, 4, 3).get("stock0", 0) > 0),
			"ore travels miner -> belt -> chest in the client's own simulation")

	var bob := _make("bob")
	bob.connect_to("127.0.0.1", PORT)
	check(await _pump(5.0, func() -> bool: return _tile(bob, 4, 3).get("kind", 0) == CHEST),
			"late joiner sees what was built before joining")
	check(bob.sync.get_stats().snapshots == 1, "late joiner was sent one snapshot")

	var cat := _make("cat")
	cat.connect_to("127.0.0.1", PORT)
	check(await _pump(5.0, func() -> bool: return cat.sync.get_state() == cat.sync.STATE_REFUSED),
			"third player is refused at --players 2, so the server's own slot is not counted")
	cat.disconnect_link()
	clients.erase(cat)

	var names: Array = bob.sync.get_players().map(func(p: Dictionary) -> String: return p.name)
	check(names == ["ann", "bob"], "roster lists real players only, got %s" % str(names))

	ann.sync.set_position(Vector2(10.5, 7.0))
	check(await _pump(3.0, func() -> bool:
			return bob.sync.get_position(ann.sync.get_player_id()).is_equal_approx(Vector2(10.5, 7.0))),
			"avatar position reaches the other player")

	await _pump(4.5)  # at least two hash checks
	check(ann.sync.get_stats().desynced == 0 and bob.sync.get_stats().desynced == 0,
			"both simulations match the server")

	var bob_id: int = bob.sync.get_player_id()
	bob.disconnect_link()
	bob.sync.build(12, 12, BELT, EAST)  # while offline: must not be lost
	await _pump(0.5)
	ann.sync.build(10, 10, CHEST, EAST)
	await _pump(1.0)
	bob.connect_to("127.0.0.1", PORT)
	check(await _pump(5.0, func() -> bool: return _tile(bob, 10, 10).get("kind", 0) == CHEST),
			"reconnecting player catches up")
	check(bob.sync.get_stats().replays == 1 and bob.sync.get_stats().snapshots == 1,
			"caught up by replaying commands, not by a new snapshot")
	check(bob.sync.get_player_id() == bob_id, "reconnecting player keeps the same identity")
	check(await _pump(3.0, func() -> bool: return _tile(ann, 12, 12).get("kind", 0) == BELT),
			"command issued while offline arrives after reconnect")

	bob.sync.debug_corrupt(60, 60)
	check(_tile(bob, 60, 60).get("kind", 0) == CHEST, "corruption is in place")
	check(await _pump(7.0, func() -> bool: return _tile(bob, 60, 60).is_empty()),
			"server repairs the corrupted region")
	check(bob.sync.get_stats().desynced >= 1 and bob.sync.get_stats().repaired >= 1,
			"the repair came from desync detection")
	check(ann.sync.get_stats().desynced == 0, "other players were not affected")

	bob.disconnect_link()  # frees a seat for the demo scene
	clients.erase(bob)
	await _pump(0.5)
	await _check_demo_scene()

	_finish(1 if failures > 0 or not errors.seen.is_empty() else 0)


## The real scene and its input handlers, which nothing above runs.
func _check_demo_scene() -> void:
	var demo: Node = load("res://main.tscn").instantiate()
	root.add_child(demo)
	demo.port = PORT
	demo._start(false)
	check(await _pump(5.0, func() -> bool: return demo.client.is_playing()), "demo scene joins")
	demo.avatar = Vector2(40, 30)  # keeps the tile under the mouse on the map
	await _pump(0.2)
	var tile: Vector2i = demo._mouse_tile()
	_press(demo, KEY_4)
	_click(demo, MOUSE_BUTTON_LEFT)
	check(await _pump(3.0, func() -> bool: return _tile(demo.client, tile.x, tile.y).get("kind", 0) == CHEST),
			"left click builds the selected kind")
	_click(demo, MOUSE_BUTTON_RIGHT)
	check(await _pump(3.0, func() -> bool: return _tile(demo.client, tile.x, tile.y).is_empty()),
			"right click removes it")
	_press(demo, KEY_R)
	_press(demo, KEY_X)
	check(not demo.client.has_link(), "X drops the link")
	await _pump(0.5)
	_press(demo, KEY_X)
	check(await _pump(5.0, demo.client.is_playing), "X restores the link")
	_press(demo, KEY_C)
	await _pump(0.5)
	demo.free()


func _press(demo: Node, key: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = key
	event.pressed = true
	demo._unhandled_input(event)


func _click(demo: Node, button: MouseButton) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = true
	demo._unhandled_input(event)


func _make(player_name: String) -> NetClient:
	var client := NetClient.new(player_name)
	clients.append(client)
	return client


func _tile(client: NetClient, x: int, y: int) -> Dictionary:
	for tile: Dictionary in client.sync.get_tiles():
		if tile.x == x and tile.y == y:
			return tile
	return {}


## Runs all clients for up to `seconds`, stopping early once `done` is true.
func _pump(seconds: float, done := Callable()) -> bool:
	var start := Time.get_ticks_msec()
	var last := start
	while Time.get_ticks_msec() - start < seconds * 1000.0:
		await process_frame
		var now := Time.get_ticks_msec()
		for client: NetClient in clients:
			client.poll((now - last) / 1000.0)
		last = now
		if done.is_valid() and done.call():
			return true
	return false


func check(ok: bool, what: String) -> void:
	if ok:
		print("  ok   ", what)
	else:
		failures += 1
		printerr("  FAIL ", what)


func _finish(code: int) -> void:
	if server_pid > 0:
		OS.kill(server_pid)
	for error in errors.seen:
		printerr("  logged: ", error)
	print("PASS" if code == 0 else "FAILED (%d checks, %d logged errors)" % [failures, errors.seen.size()])
	quit(code)
