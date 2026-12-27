extends "res://rooms/room_store.gd"
## A room on the Cloudflare Worker: one WebSocket to one Durable Object.

signal _replied(id: int, reply: Dictionary)

const TIMEOUT := 10.0
const PING_EVERY := 30.0

var _base := ""
var _url := ""
var _socket: WebSocketPeer
var _token := Crypto.new().generate_random_bytes(24).hex_encode()  # who we are
var _watching: Array[String] = []
var _next := 0
var _waiting := {}  # request id -> true
var _ping := 0.0
var _retry := 0.0
var _signing_in := false


func _init(server: Dictionary) -> void:
	_base = server.url


func open(room: String) -> bool:
	_url = "%s/rooms/%s" % [_base, room]
	return await _connect()


func _connect() -> bool:
	_signing_in = true
	_socket = WebSocketPeer.new()
	var ok := _socket.connect_to_url(_url) == OK
	var end := Time.get_ticks_msec() + int(TIMEOUT * 1000)
	while ok and _socket and _socket.get_ready_state() == WebSocketPeer.STATE_CONNECTING:
		if Time.get_ticks_msec() > end:
			ok = false
		else:
			await get_tree().process_frame
	if ok and _socket:
		var reply: Dictionary = await _ask({"op": "auth", "token": _token})
		ok = reply.ok
		if ok:
			uid = reply.value
	_signing_in = false
	return ok


func fetch(path: String) -> Dictionary:
	var reply: Dictionary = await _ask({"op": "get", "path": path})
	return {"ok": reply.ok, "value": reply.get("value")}


func update(values: Dictionary) -> bool:
	return (await _ask({"op": "update", "values": values})).ok


func remove_room() -> bool:
	return (await _ask({"op": "remove"})).ok


func watch(path: String) -> bool:
	if not _watching.has(path):
		_watching.append(path)
	return (await _ask({"op": "watch", "path": path})).ok


func close() -> void:
	_watching.clear()
	_url = ""
	if _socket:
		_socket.close()


func _ask(message: Dictionary) -> Dictionary:
	if not _socket or _socket.get_ready_state() != WebSocketPeer.STATE_OPEN:
		return {"ok": false}
	_next += 1
	var id := _next
	message.id = id
	_waiting[id] = true
	_socket.send_text(JSON.stringify(message))
	while true:
		var got: Array = await _replied
		if got[0] == id:
			return got[1]
	return {"ok": false}


func _process(delta: float) -> void:
	if not _socket:
		return
	_socket.poll()
	while _socket.get_available_packet_count() > 0:
		_receive(_socket.get_packet().get_string_from_utf8())
	match _socket.get_ready_state():
		WebSocketPeer.STATE_OPEN:
			_ping += delta
			if _ping >= PING_EVERY:
				_ping = 0.0
				_socket.send_text("ping")  # answered without waking the room
		WebSocketPeer.STATE_CLOSED:
			_on_lost(delta)


func _receive(text: String) -> void:
	if text == "pong":
		return
	var message: Variant = JSON.parse_string(text)
	if not message is Dictionary:
		return
	if message.has("watch"):
		changed.emit(message.watch, message.get("value"))
	else:
		var id := int(message.id)
		_waiting.erase(id)
		_replied.emit(id, message)


## Fails what was asked, then links again and asks for the watches once more.
func _on_lost(delta: float) -> void:
	for id: int in _waiting.keys():
		_waiting.erase(id)
		_replied.emit(id, {"ok": false})
	if _url == "" or _signing_in:
		return
	_retry += delta
	if _retry < 2.0:
		return
	_retry = 0.0
	if await _connect():
		for path in _watching:
			await watch(path)
