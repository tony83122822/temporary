extends SceneTree
## Turn-based rooms against the local Firebase emulators and Cloudflare Worker,
## which must both be running (see rooms/README.md).
## Run: godot --headless --path framework-testing -s res://tests/rooms_test.gd -- [firebase|cloudflare]

const RoomSession := preload("res://rooms/room_session.gd")
const Backends := preload("res://rooms/backends.gd")

var failures := 0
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
	create_timer(150.0).timeout.connect(func() -> void:
		printerr("FAIL: test timed out")
		_finish(2))
	_run()


func _run() -> void:
	await process_frame
	var backends := OS.get_cmdline_user_args()
	if backends.is_empty():
		backends = PackedStringArray(["firebase", "cloudflare"])
	for backend in backends:
		await _play(backend, "crazy_eights")
		await _play(backend, "goofspiel")
		await _table(backend)
	for error in errors.seen:
		printerr("logged: " + error)
	check(errors.seen.is_empty(), "no engine or script errors were logged")
	print("%d failures" % failures)
	_finish(1 if failures else 0)


func _finish(code: int) -> void:
	quit(code)


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		failures += 1


func until(condition: Callable, seconds := 8.0) -> bool:
	var end := Time.get_ticks_msec() + int(seconds * 1000)
	while Time.get_ticks_msec() < end:
		if condition.call():
			return true
		await process_frame
	return false


func _session(backend: String) -> RoomSession:
	var session := RoomSession.new()
	session.store = Backends.create(backend, "local")
	root.add_child(session)
	return session


## A full game between a host and one joiner, each with its own sign-in.
func _play(backend: String, game: String) -> void:
	var label := "%s %s: " % [backend, game]
	var host := _session(backend)
	var guest := _session(backend)
	var late := _session(backend)

	check(await host.host(game, 2, "ann") == "", label + "host opens a room")
	check(await guest.join(host.code.to_lower(), "bob") == "", label + "second player joins by code")
	check(await late.join(host.code, "eve") == "The room is full", label + "a third is turned away")
	check(await until(func() -> bool:
		return host.state.get("started", false) and guest.state.get("started", false)),
		label + "the game starts when the seats are full")
	check(guest.seat == 1 and guest.state.players == ["ann", "bob"], label + "both see who is playing")

	var mine: Array = guest.state.view.hand
	var theirs: Array = host.state.view.hand
	check(not mine.is_empty() and mine.all(func(card: String) -> bool: return not theirs.has(card)),
		label + "each player holds different cards")
	check(not guest.state.view.has("hands"), label + "no view carries the other hand")

	# The second player tries something the rules refuse.
	var refused_id := guest.submit("play ZZ")
	check(await until(func() -> bool: return guest.state.ack.id == refused_id), label + "the referee answers")
	check(not guest.state.ack.ok and not guest.waiting, label + "and refuses a move that is not allowed")

	var moves := 0
	while host.state.view.winner == -1 and moves < 300:
		var acted := false
		for session in [host, guest]:
			if session.waiting:
				continue
			var action := choose(game, session.state.view)
			if action == "":
				continue
			var id: int = session.submit(action)
			acted = await until(func() -> bool: return session.state.ack.id == id)
			if not acted or not session.state.ack.ok:
				check(false, label + "move '%s' accepted" % action)
				moves = 300
			# Wait for the other side to see the result before it decides.
			var v: int = session.state.v
			await until(func() -> bool: return host.state.v >= v and guest.state.v >= v)
			moves += 1
			break
		if not acted:
			await process_frame
	check(host.state.view.winner != -1, label + "the game reaches a result after %d moves" % moves)
	check(await until(func() -> bool: return guest.state.view.winner == host.state.view.winner),
		label + "both players see the same result")

	var why := []
	guest.closed.connect(func(text: String) -> void: why.append(text))
	await host.leave()
	check(await until(func() -> bool: return not why.is_empty()), label + "the guest is told the room closed")
	for session in [host, guest, late]:
		session.queue_free()


func choose(game: String, view: Dictionary) -> String:
	if view.winner != -1:
		return ""
	if game == "goofspiel":
		return "" if view.mine != "" else "bid " + view.hand[0]
	if view.turn != view.seat:
		return ""
	for card: String in view.hand:
		if card[0] == "8":
			return "play %s S" % card
		if card[1] == view.suit or card[0] == view.top[0]:
			return "play " + card
	return "draw"


## The Card3D table: the host drags a card with the addon's own calls.
func _table(backend: String) -> void:
	var label := "%s table: " % backend
	var scene: Node = load("res://rooms/cards.tscn").instantiate()
	root.add_child(scene)
	scene.select(backend, "local", "goofspiel")
	await scene.host_room()
	var guest := _session(backend)
	check(await guest.join(scene.session.code, "bob") == "", label + "a player joins the table's room")
	check(await until(func() -> bool: return scene.hand.get_card_count() == 13), label + "the hand is dealt")
	check(scene.pile.get_card_count() == 0 and scene.prize.get_card_count() == 1, label + "the prize is on show")

	var card: CardNode3D = scene.hand.get_card(4)
	check(scene.table.pick_up(card) and scene.table.drop_on(scene.pile), label + "a card can be dragged to bid")
	check(await until(func() -> bool: return scene.session.state.view.mine != ""), label + "the bid is recorded")
	check(scene.hand.get_card_count() == 12 and scene.pile.get_card_count() == 1, label + "and stays on the pile")
	var second: CardNode3D = scene.hand.get_card(0)
	check(not (scene.table.pick_up(second) and scene.table.drop_on(scene.pile)), label + "only one bid a round")
	scene.table.cancel_drag()

	check(await until(func() -> bool: return guest.state.get("started", false)), label + "the other player sees the deal")
	guest.submit("bid " + guest.state.view.hand[0])
	check(await until(func() -> bool: return scene.session.state.view.round == 2), label + "both bids end the round")
	check(await until(func() -> bool: return scene.pile.get_card_count() == 0), label + "the pile clears")
	await scene.leave_room()
	scene.queue_free()
	guest.queue_free()
