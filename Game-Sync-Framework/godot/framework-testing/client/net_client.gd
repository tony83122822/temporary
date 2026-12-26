extends RefCounted
## One player's link to the dedicated server. ENet carries the bytes here;
## GsfClient (C++, from the framework) does the synchronisation.

var sync := GsfClient.new()

var _host: ENetConnection
var _peer: ENetPacketPeer
var _tick_debt := 0.0


func _init(player_name: String) -> void:
	sync.setup(player_name)
	sync.outgoing.connect(_send)


## Also used to reconnect: GsfClient keeps its session, so the server replays
## what was missed.
func connect_to(address: String, port: int) -> Error:
	disconnect_link()
	_host = ENetConnection.new()
	var error := _host.create_host(1, 2)
	if error == OK:
		_peer = _host.connect_to_host(address, port, 2)
	if _peer == null:
		_host = null
		return ERR_CANT_CONNECT
	return OK


func disconnect_link() -> void:
	if _host == null:
		return
	if _peer:
		_peer.peer_disconnect_now()
		_peer = null
	_host.destroy()
	_host = null
	sync.link_closed()


func has_link() -> bool:
	return _host != null


func is_playing() -> bool:
	return sync.get_state() == GsfClient.STATE_PLAYING


## Call every frame.
func poll(delta: float) -> void:
	_receive()
	var tick := 1.0 / sync.get_ticks_per_second()
	_tick_debt = minf(_tick_debt + delta, tick * 5)
	while _tick_debt >= tick:
		_tick_debt -= tick
		sync.update()
	if _host:
		_host.flush()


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
	if _peer == null or _peer.get_state() != ENetPacketPeer.STATE_CONNECTED:
		return
	_peer.send(channel, data, ENetPacketPeer.FLAG_RELIABLE if channel == 0 else 0)
