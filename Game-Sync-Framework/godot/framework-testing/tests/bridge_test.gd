extends SceneTree
## A player who reaches the dedicated server over a WebSocket, as one coming
## through a web tunnel does, playing beside one on ENet.
## Run: godot --headless --path framework-testing -s res://tests/bridge_test.gd
## Add "-- wss://HOST" to send that player through a tunnel to port 8910.

const NetClient := preload("res://client/net_client.gd")
const Bridge := preload("res://client/ws_bridge.gd")
const SERVER_PORT := 17778
const BRIDGE_PORT := 8910
const MINER := 1
const BELT := 2
const CHEST := 4
const EAST := 0

var failures := 0
var clients: Array = []
var server_pid := -1
var bridge := Bridge.new()
var errors := ErrorCounter.new()


class ErrorCounter extends Logger:
	var seen: Array[String] = []
	var _lock := Mutex.new()

	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, _error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		_lock.lock()
		seen.append("%s:%d %s: %s %s" % [file, line, function, code, rationale])
		_lock.unlock()


func _initialize() -> void:
	OS.add_logger(errors)
	Engine.max_fps = 120
	create_timer(100.0).timeout.connect(func() -> void:
		printerr("FAIL: test timed out")
		_finish(2))
	_run()


func _run() -> void:
	await process_frame
	var arguments := OS.get_cmdline_user_args()
	var local := "ws://127.0.0.1:%d" % BRIDGE_PORT
	var address: String = arguments[0] if arguments.size() > 0 else local
	server_pid = OS.create_process(ProjectSettings.globalize_path("res://bin/gsf_server.exe"),
			["--port", str(SERVER_PORT), "--bind", "127.0.0.1", "--players", "2", "--seconds", "120"])
	check(server_pid > 0, "server starts")
	check(bridge.start(BRIDGE_PORT, SERVER_PORT) == OK, "bridge listens")

	var ann := _make("ann")
	ann.connect_to("127.0.0.1", SERVER_PORT)
	check(await _pump(5.0, ann.is_playing), "ENet player joins")
	ann.sync.build(2, 3, MINER, EAST)
	ann.sync.build(3, 3, BELT, EAST)
	ann.sync.build(4, 3, CHEST, EAST)

	var bob := _make("bob")
	bob.connect_to(address, 0)
	check(await _pump(10.0, bob.is_playing), "WebSocket player joins through %s" % ("the bridge" if address == local else "the tunnel"))
	if not bob.is_playing():
		return _finish(1)
	check(await _pump(8.0, func() -> bool: return _tile(bob, 4, 3).get("stock0", 0) > 0),
			"WebSocket player sees the factory running")

	var round_trips: Array[String] = []
	for who: NetClient in [ann, bob]:
		var x := 20 if who == ann else 21
		var start := Time.get_ticks_msec()
		who.sync.build(x, 20, CHEST, EAST)
		check(await _pump(5.0, func() -> bool: return _tile(who, x, 20).get("kind", 0) == CHEST),
				"own command comes back")
		round_trips.append("%d ms" % (Time.get_ticks_msec() - start))
	print("  time from command to result: ENet %s, WebSocket %s" % round_trips)
	check(await _pump(3.0, func() -> bool: return _tile(ann, 21, 20).get("kind", 0) == CHEST),
			"ENet player sees what the WebSocket player built")

	bob.sync.set_position(Vector2(10.5, 7.0))
	check(await _pump(3.0, func() -> bool:
			return ann.sync.get_position(bob.sync.get_player_id()).is_equal_approx(Vector2(10.5, 7.0))),
			"position reaches the other player")

	# Traffic with both players moving 20 times a second.
	var sent := bridge.sent_bytes
	var received := bridge.received_bytes
	var messages := bridge.sent_messages
	var began := Time.get_ticks_msec()
	while Time.get_ticks_msec() - began < 5000:
		ann.sync.set_position(Vector2(1, 1))
		bob.sync.set_position(Vector2(2, 2))
		await _pump(0.05)
	var seconds := (Time.get_ticks_msec() - began) / 1000.0
	print("  bridge payload, 2 players: to the joiner %d B/s in %d messages/s, from the joiner %d B/s" %
			[(bridge.sent_bytes - sent) / seconds, (bridge.sent_messages - messages) / seconds,
			(bridge.received_bytes - received) / seconds])

	bob.sync.debug_corrupt(60, 60)
	check(await _pump(8.0, func() -> bool: return _tile(bob, 60, 60).is_empty()), "damaged region is repaired")

	var bob_id: int = bob.sync.get_player_id()
	bob.disconnect_link()
	ann.sync.build(10, 10, CHEST, EAST)
	await _pump(1.0)
	bob.connect_to(address, 0)
	check(await _pump(10.0, func() -> bool: return _tile(bob, 10, 10).get("kind", 0) == CHEST),
			"reconnecting WebSocket player catches up")
	check(bob.sync.get_stats().replays == 1 and bob.sync.get_player_id() == bob_id,
			"by replay, as the same player")

	var cat := _make("cat")
	cat.connect_to(local.replace("ws://", "http://"), 0)  # tunnels print http(s) addresses
	check(await _pump(5.0, func() -> bool: return cat.sync.get_state() == cat.sync.STATE_REFUSED),
			"a refusal arrives before the link closes")
	cat.disconnect_link()
	clients.erase(cat)

	var junk := await _raw(local)
	junk.send_text("hello")
	check(await _closed(junk, 5.0), "a link that sends text is closed")
	var silent := await _raw(local)
	check(await _closed(silent, 14.0), "a link that says nothing is closed")
	check(bob.is_playing(), "the real player is unaffected")

	# The real scene hosting, as with "-- --host --web".
	var demo: Node = load("res://main.tscn").instantiate()
	root.add_child(demo)
	demo.port = SERVER_PORT + 1
	demo.web_port = BRIDGE_PORT + 1
	demo._start(true)
	var dan := _make("dan")
	await _pump(1.0)
	dan.connect_to("ws://127.0.0.1:%d" % demo.web_port, 0)
	check(await _pump(8.0, dan.is_playing), "a web player joins the game scene's server")
	dan.disconnect_link()
	demo.free()

	_finish(1 if failures > 0 or not errors.seen.is_empty() else 0)


func _raw(address: String) -> WebSocketPeer:
	var socket := WebSocketPeer.new()
	socket.connect_to_url(address)
	await _pump(3.0, func() -> bool:
		socket.poll()
		return socket.get_ready_state() == WebSocketPeer.STATE_OPEN)
	check(socket.get_ready_state() == WebSocketPeer.STATE_OPEN, "raw link opens")
	return socket


func _closed(socket: WebSocketPeer, seconds: float) -> bool:
	return await _pump(seconds, func() -> bool:
		socket.poll()
		return socket.get_ready_state() == WebSocketPeer.STATE_CLOSED)


func _make(player_name: String) -> NetClient:
	var client := NetClient.new(player_name)
	clients.append(client)
	return client


func _tile(client: NetClient, x: int, y: int) -> Dictionary:
	for tile: Dictionary in client.sync.get_tiles():
		if tile.x == x and tile.y == y:
			return tile
	return {}


func _pump(seconds: float, done := Callable()) -> bool:
	var start := Time.get_ticks_msec()
	var last := start
	while Time.get_ticks_msec() - start < seconds * 1000.0:
		await process_frame
		var now := Time.get_ticks_msec()
		bridge.poll()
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
	bridge.stop()
	if server_pid > 0:
		OS.kill(server_pid)
	for error in errors.seen:
		printerr("  logged: ", error)
	print("PASS" if code == 0 else "FAILED (%d checks, %d logged errors)" % [failures, errors.seen.size()])
	quit(code)
