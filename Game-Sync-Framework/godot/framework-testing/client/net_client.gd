extends RefCounted
## One player's link to the dedicated server. ENet carries the bytes, or a
## WebSocket to the host's bridge (ws_bridge.gd) when the address is a URL.
## GsfClient (C++, from the framework) does the synchronisation.

var sync := GsfClient.new()

var _host: ENetConnection
var _peer: ENetPacketPeer
var _socket: WebSocketPeer
var _socket_open := false
var _tick_debt := 0.0


func _init(player_name: String) -> void:
	sync.setup(player_name)
	sync.outgoing.connect(_send)


## Also used to reconnect: GsfClient keeps its session, so the server replays
## what was missed. A ws:// or wss:// address ignores the port.
func connect_to(address: String, port: int) -> Error:
	disconnect_link()
	if address.contains("://"):
		return _connect_socket(address)
	_host = ENetConnection.new()
	var error := _host.create_host(1, 2)
	if error == OK:
		_peer = _host.connect_to_host(address, port, 2)
	if _peer == null:
		_host = null
		return ERR_CANT_CONNECT
	return OK


func disconnect_link() -> void:
	if not has_link():
		return
	if _socket:
		_socket.close()
		_socket.poll()
		_socket = null
		_socket_open = false
	if _host:
		if _peer:
			_peer.peer_disconnect_now()
			_peer = null
		_host.destroy()
		_host = null
	sync.link_closed()


func has_link() -> bool:
	return _host != null or _socket != null


func is_playing() -> bool:
	return sync.get_state() == GsfClient.STATE_PLAYING


## Call every frame.
func poll(delta: float) -> void:
	if _socket:
		_receive_socket()
	else:
		_receive()
	var tick := 1.0 / sync.get_ticks_per_second()
	_tick_debt = minf(_tick_debt + delta, tick * 5)
	while _tick_debt >= tick:
		_tick_debt -= tick
		sync.update()
	if _host:
		_host.flush()
	if _socket:
		_socket.poll()


func _connect_socket(address: String) -> Error:
	_socket = WebSocketPeer.new()
	_socket.inbound_buffer_size = 4 << 20  # a snapshot can be large
	# A tunnel prints its address as https://, the socket form of which is wss://.
	var error := _socket.connect_to_url(
			address.replace("https://", "wss://").replace("http://", "ws://"))
	if error != OK:
		_socket = null
	return error


func _receive_socket() -> void:
	_socket.poll()
	var state := _socket.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN and not _socket_open:
		_socket_open = true
		sync.link_opened()
	while _socket and _socket.get_available_packet_count() > 0:
		var message := _socket.get_packet()
		if message.size() > 1:
			sync.receive(message[0], message.slice(1))
	if _socket and state == WebSocketPeer.STATE_CLOSED:
		disconnect_link()


func _receive() -> void:
	while _host:
		var event := _host.service()
		match event[0]:
			ENetConnection.EVENT_CONNECT:
				sync.link_opened()
			ENetConnection.EVENT_RECEIVE:
				sync.receive(event[3], event[1].get_packet())
			ENetConnection.EVENT_DISCONNECT, ENetConnection.EVENT_ERROR:
				_peer = null
				disconnect_link()
			_:
				return


func _send(channel: int, data: PackedByteArray) -> void:
	if _socket:
		if _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
			_socket.send(PackedByteArray([channel]) + data)
		return
	if _peer == null or _peer.get_state() != ENetPacketPeer.STATE_CONNECTED:
		return
	_peer.send(channel, data, ENetPacketPeer.FLAG_RELIABLE if channel == 0 else 0)
