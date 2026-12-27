extends Node
## A seat in a turn-based room. The host is the referee: it alone runs the C++
## rules, reads what the others ask in "inbox", and writes what each may see to
## "views". Everyone else only asks and watches.
##
## Set "store" (see backends.gd) before adding to the tree, then host() or join().

## state: {v, game, seats, players, started, ack: {id, ok}, view}
signal updated(state: Dictionary)
signal closed(why: String)

const CODE_LETTERS := "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

var store: Node
var code := ""
var seat := -1
var is_host := false
var state := {}
## True while a move has been asked and not yet answered.
var waiting := false

var _name := ""
var _asked := 0  # number of our last move
var _rules: Object  # GsfTurnGame, host only
var _game := ""
var _seats := 0
var _players: Array = []
var _done: Array = []  # host: last move handled, by seat
var _acks: Array = []
var _version := 0
var _started := false


func _ready() -> void:
	add_child(store)
	store.changed.connect(_on_changed)
	store.failed.connect(func(why: String) -> void: closed.emit(why))


## Returns "" when the room is open, otherwise what went wrong.
func host(game: String, seats: int, player_name: String) -> String:
	# Only the host needs the native library.
	if not ClassDB.class_exists("GsfTurnGame"):
		return "This build cannot host: the C++ library is not loaded"
	_rules = ClassDB.instantiate("GsfTurnGame")
	if not _rules.setup(game) or seats < _rules.get_min_players() or seats > _rules.get_max_players():
		return "That game does not take %d players" % seats
	_name = player_name.left(32)
	_game = game
	_seats = seats
	is_host = true
	seat = 0
	code = ""
	for byte in Crypto.new().generate_random_bytes(6):
		code += CODE_LETTERS[byte % CODE_LETTERS.length()]
	if not await store.open(code):
		return "Cannot reach the server"
	if not await store.update({"meta": {"host": store.uid, "game": game, "seats": seats}}):
		return "The server refused to make the room"
	_players.resize(seats)
	_players.fill("")
	_players[0] = _name
	_done.resize(seats)
	_done.fill(0)
	_acks.resize(seats)
	_acks.fill({"id": 0, "ok": true})
	if not await store.update({"inbox/s0": _entry("")}) or not await store.watch("inbox"):
		return "The server refused the host's seat"
	_publish()
	return ""


func join(room: String, player_name: String) -> String:
	code = room.strip_edges().to_upper()
	_name = player_name.left(32)
	if code.length() != 6:
		return "A room code has six characters"
	if not await store.open(code):
		return "Cannot reach the server"
	var meta: Variant = (await store.fetch("meta")).value
	if not meta is Dictionary:
		return "No such room"
	_game = meta.game
	_seats = int(meta.seats)
	for n in range(1, _seats):
		seat = n
		# The server lets only one player have a seat.
		if await store.update({"inbox/s%d" % n: _entry("")}):
			return "" if await store.watch("views/s%d" % n) else "The server refused the seat"
	seat = -1
	return "The room is full"


## Asks for a move and returns its number. The answer arrives as state.ack.
func submit(action: String) -> int:
	_asked += 1
	waiting = true
	if is_host:
		_apply.call_deferred(_asked, action)
	else:
		_send(_asked, action)
	return _asked


func leave() -> void:
	if is_host:
		await store.remove_room()
	store.close()


func _entry(action: String) -> Dictionary:
	return {"uid": store.uid, "name": _name, "id": _asked, "action": action}


func _send(id: int, action: String) -> void:
	if not await store.update({"inbox/s%d" % seat: _entry(action)}) and id == _asked:
		waiting = false
		closed.emit("The move could not be sent")


func _on_changed(path: String, value: Variant) -> void:
	if path == "inbox":
		_read_inbox(value)
	elif value == null:
		if state.has("v"):
			closed.emit("The room was closed")
	else:
		var next: Dictionary = JSON.parse_string(value.json)
		if next.v < state.get("v", 0):
			return
		_numbers(next)
		state = next
		if state.ack.id >= _asked:
			waiting = false
		updated.emit(state)


## JSON has only floating-point numbers; the views hold whole ones.
func _numbers(value: Variant) -> void:
	for key: Variant in (range(value.size()) if value is Array else value.keys()):
		var item: Variant = value[key]
		if item is float:
			value[key] = int(item)
		elif item is Array or item is Dictionary:
			_numbers(item)


# --- Referee ---

func _read_inbox(inbox: Variant) -> void:
	if not inbox is Dictionary:
		return
	var is_news := false
	for n in range(1, _seats):
		var entry: Variant = inbox.get("s%d" % n)
		if not entry is Dictionary:
			continue
		if _players[n] != entry.name:
			_players[n] = entry.name
			is_news = true
		var id := int(entry.id)
		if _started and id > _done[n]:
			_done[n] = id
			_acks[n] = {"id": id, "ok": _rules.act(n, entry.action)}
			is_news = true
	if not _started and not _players.has(""):
		_started = _rules.start(_seats, Crypto.new().generate_random_bytes(16))
		is_news = true
	if is_news:
		_publish()


func _apply(id: int, action: String) -> void:
	_acks[0] = {"id": id, "ok": _started and _rules.act(0, action)}
	_publish()


func _view_for(n: int) -> Dictionary:
	return {
		"v": _version, "game": _game, "seats": _seats, "players": _players.duplicate(), "started": _started,
		"ack": _acks[n], "view": JSON.parse_string(_rules.view(n)) if _started else {},
	}


func _publish() -> void:
	_version += 1
	var views := {}
	for n in range(1, _seats):
		if _players[n] != "":
			views["views/s%d" % n] = {"v": _version, "json": JSON.stringify(_view_for(n))}
	state = _view_for(0)
	_numbers(state)
	waiting = false
	updated.emit(state)
	if not views.is_empty():
		_write(views, _version)


func _write(views: Dictionary, version: int) -> void:
	while not await store.update(views):
		await get_tree().create_timer(2.0).timeout
		if version != _version or not is_inside_tree():
			return  # something newer is on its way
