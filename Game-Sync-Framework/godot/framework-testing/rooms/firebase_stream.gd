extends RefCounted
## One Realtime Database path followed over server-sent events. Call poll()
## every frame.

signal changed(value: Variant)
signal failed(why: String)
## The token is no longer accepted; open() again with a fresh one.
signal expired

var _client := HTTPClient.new()
var _url := ""
var _requested := false
var _buffer := PackedByteArray()
var _value: Variant = null
var _retry := 0.0


func open(url: String) -> void:
	_url = url
	_requested = false
	_buffer.clear()
	_client.close()
	var parts := split_url(url)
	var error := _client.connect_to_host(parts.host, parts.port, TLSOptions.client() if parts.tls else null)
	if error != OK:
		_retry = 2.0


func close() -> void:
	_url = ""
	_client.close()


static func split_url(url: String) -> Dictionary:
	var tls := url.begins_with("https://")
	var rest := url.get_slice("://", 1)
	var slash := rest.find("/")
	var authority := rest if slash < 0 else rest.left(slash)
	var colon := authority.find(":")
	return {
		"tls": tls,
		"host": authority if colon < 0 else authority.left(colon),
		"port": (443 if tls else 80) if colon < 0 else int(authority.substr(colon + 1)),
		"path": "/" if slash < 0 else rest.substr(slash),
	}


func poll(delta: float) -> void:
	if _url == "":
		return
	if _retry > 0.0:
		_retry -= delta
		if _retry <= 0.0:
			open(_url)
		return
	_client.poll()
	match _client.get_status():
		HTTPClient.STATUS_CONNECTED:
			if _requested:
				_retry = 1.0  # the stream ended
			else:
				_requested = true
				_client.request(HTTPClient.METHOD_GET, split_url(_url).path, ["Accept: text/event-stream"])
		HTTPClient.STATUS_BODY:
			_read()
		HTTPClient.STATUS_RESOLVING, HTTPClient.STATUS_CONNECTING, HTTPClient.STATUS_REQUESTING:
			pass
		_:
			_retry = 2.0


func _read() -> void:
	var code := _client.get_response_code()
	if code == 307:  # the database moved to another server
		for header in _client.get_response_headers():
			if header.to_lower().begins_with("location:"):
				open(header.substr(9).strip_edges())
				return
	if code != 200:
		close()
		failed.emit("The database refused to stream (%d)" % code)
		return
	_buffer.append_array(_client.read_response_body_chunk())
	while true:
		var end := _event_end()
		if end < 0:
			return
		var text := _buffer.slice(0, end).get_string_from_utf8()
		_buffer = _buffer.slice(end + 2)
		_handle(text.get_slice("\n", 0).trim_prefix("event: "), text.get_slice("\n", 1).trim_prefix("data: "))
		if _url == "":
			return


## Index of the blank line that ends the first event, or -1.
func _event_end() -> int:
	var at := _buffer.find(10)
	while at >= 0 and at + 1 < _buffer.size():
		if _buffer[at + 1] == 10:
			return at
		at = _buffer.find(10, at + 1)
	return -1


## "put" replaces what is at a path below the watched one; "patch" replaces the
## named children of it. Null removes.
func _handle(event: String, data: String) -> void:
	if event == "auth_revoked":
		expired.emit()
	elif event == "cancel":
		close()
		failed.emit("The database stopped the stream")
	elif event == "put" or event == "patch":
		var message: Dictionary = JSON.parse_string(data)
		var base: Array = Array(message.path.split("/", false))
		if event == "put":
			_assign(base, message.data)
		else:
			for key: String in message.data:
				_assign(base + Array(key.split("/", false)), message.data[key])
		changed.emit(_value.duplicate(true) if _value is Dictionary else _value)


func _assign(keys: Array, value: Variant) -> void:
	if keys.is_empty():
		_value = value
		return
	if not _value is Dictionary:
		_value = {}
	var node: Dictionary = _value
	for key: String in keys.slice(0, -1):
		if not node.get(key) is Dictionary:
			node[key] = {}
		node = node[key]
	if value == null:
		node.erase(keys[-1])
	else:
		node[keys[-1]] = value
