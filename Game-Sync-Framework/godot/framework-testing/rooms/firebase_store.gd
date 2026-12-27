extends "res://rooms/room_store.gd"
## A room in the Firebase Realtime Database, over its REST interface, signed in
## anonymously. Changes arrive on a server-sent-events stream.

signal _free

const Stream := preload("res://rooms/firebase_stream.gd")

var _server: Dictionary
var _room := ""
var _token := ""
var _refresh_token := ""
var _expires_at := 0
var _streams := {}  # path -> Stream
var _http := HTTPRequest.new()
var _busy := false


func _init(server: Dictionary) -> void:
	_server = server
	_http.timeout = 15.0
	add_child(_http)


func open(room: String) -> bool:
	_room = room
	var reply := await _call(HTTPClient.METHOD_POST, "%s/accounts:signUp?key=%s" % [_server.auth_url, _server.api_key],
			JSON.stringify({"returnSecureToken": true}))
	if not reply.ok or not reply.value is Dictionary:
		return false
	uid = reply.value.localId
	_keep(reply.value.idToken, reply.value.refreshToken, reply.value.expiresIn)
	return true


func fetch(path: String) -> Dictionary:
	await _renew_if_old()
	return await _call(HTTPClient.METHOD_GET, _address(path))


func update(values: Dictionary) -> bool:
	await _renew_if_old()
	return (await _call(HTTPClient.METHOD_PATCH, _address(""), JSON.stringify(values))).ok


func remove_room() -> bool:
	await _renew_if_old()
	return (await _call(HTTPClient.METHOD_DELETE, _address(""))).ok


func watch(path: String) -> bool:
	await _renew_if_old()
	# A refused stream reports it late, so ask plainly first.
	if not (await _call(HTTPClient.METHOD_GET, _address(path))).ok:
		return false
	var stream := Stream.new()
	stream.changed.connect(func(value: Variant) -> void: changed.emit(path, value))
	stream.failed.connect(func(why: String) -> void: failed.emit(why))
	stream.expired.connect(func() -> void: _restart(path))
	_streams[path] = stream
	stream.open(_address(path))
	return true


func close() -> void:
	for stream: Stream in _streams.values():
		stream.close()
	_streams.clear()


func _process(delta: float) -> void:
	for stream: Stream in _streams.values():
		stream.poll(delta)


func _restart(path: String) -> void:
	_expires_at = 0
	await _renew_if_old()
	if _streams.has(path):
		_streams[path].open(_address(path))


func _address(path: String) -> String:
	var url: String = "%s/rooms/%s%s.json?auth=%s" % [_server.database_url, _room,
			"" if path == "" else "/" + path, _token]
	if _server.namespace != "":
		url += "&ns=" + _server.namespace
	return url


func _keep(token: String, refresh_token: String, lifetime: String) -> void:
	_token = token
	_refresh_token = refresh_token
	_expires_at = Time.get_ticks_msec() + (int(lifetime) - 300) * 1000


## Tokens last an hour. Streams keep the old address, and are moved over when
## the database says the token has run out.
func _renew_if_old() -> void:
	if _refresh_token == "" or Time.get_ticks_msec() < _expires_at:
		return
	var reply := await _call(HTTPClient.METHOD_POST, "%s/token?key=%s" % [_server.token_url, _server.api_key],
			"grant_type=refresh_token&refresh_token=" + _refresh_token.uri_encode(),
			"application/x-www-form-urlencoded")
	if reply.ok and reply.value is Dictionary:
		_keep(reply.value.id_token, reply.value.refresh_token, reply.value.expires_in)


## One request at a time, so that writes arrive in the order they were made.
func _call(method: HTTPClient.Method, url: String, body := "", type := "application/json") -> Dictionary:
	while _busy:
		await _free
	_busy = true
	var result := {"ok": false, "value": null}
	if _http.request(url, ["Content-Type: " + type], method, body) == OK:
		var got: Array = await _http.request_completed
		result.ok = got[0] == HTTPRequest.RESULT_SUCCESS and got[1] == 200
		if result.ok:
			result.value = JSON.parse_string(got[3].get_string_from_utf8())
	_busy = false
	_free.emit()
	return result
