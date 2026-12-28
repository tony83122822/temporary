extends RefCounted
## Lets players reach the dedicated server over a WebSocket, for web tunnels such
## as ngrok, which carry no UDP. Each binary message is one channel byte and then
## what ENet would have carried. Runs beside the host's game.

const MAX_LINKS := 16
const FIRST_MESSAGE_MS := 10000
const LINGER_MS := 2000  # after the server leaves

var sent_bytes := 0      # payload to web players
var received_bytes := 0  # payload from web players
var sent_messages := 0

var _listener := TCPServer.new()
var _server_port := 0
var _links: Array[Link] = []


class Link:
	var socket := WebSocketPeer.new()
	var host: ENetConnection
	var peer: ENetPacketPeer
	var waiting: Array[PackedByteArray] = []  # arrived before ENet connected
	var deadline := 0  # ticks in ms at which to give up; 0 means never
	var ended := false  # the server has left


## Listens on this computer only: the tunnel's agent runs here too.
func start(port: int, server_port: int) -> Error:
	_server_port = server_port
	return _listener.listen(port, "127.0.0.1")


func stop() -> void:
	for link in _links:
		_drop(link)
	_links.clear()
	_listener.stop()


## Call every frame.
func poll() -> void:
	while _listener.is_connection_available():
		var stream := _listener.take_connection()
		if _links.size() >= MAX_LINKS:
			stream.disconnect_from_host()
			continue
		var link := Link.new()
		link.socket.outbound_buffer_size = 4 << 20  # a snapshot can be large
		link.deadline = Time.get_ticks_msec() + FIRST_MESSAGE_MS
		if link.socket.accept_stream(stream) == OK:
			_links.append(link)
	for i in range(_links.size() - 1, -1, -1):
		if not _serve(_links[i]):
			_drop(_links[i])
			_links.remove_at(i)


## False once the link is finished with.
func _serve(link: Link) -> bool:
	if link.deadline > 0 and Time.get_ticks_msec() > link.deadline:
		return false
	link.socket.poll()
	match link.socket.get_ready_state():
		WebSocketPeer.STATE_CLOSED:
			return false
		WebSocketPeer.STATE_OPEN:
			while link.socket.get_available_packet_count() > 0:
				var message := link.socket.get_packet()
				if link.ended:
					continue
				if link.socket.was_string_packet() or message.size() < 2 or message[0] > 1:
					return false
				# The server is only troubled once something looks like a player.
				if link.host == null and not _open(link):
					return false
				received_bytes += message.size()
				if link.peer.get_state() == ENetPacketPeer.STATE_CONNECTED:
					_forward(link, message)
				elif link.waiting.size() < 32:
					link.waiting.append(message)
	while link.host:
		var event := link.host.service()
		match event[0]:
			ENetConnection.EVENT_CONNECT:
				for message in link.waiting:
					_forward(link, message)
				link.waiting.clear()
			ENetConnection.EVENT_RECEIVE:
				var message := PackedByteArray([event[3]]) + (event[1] as ENetPacketPeer).get_packet()
				if link.socket.send(message) != OK:
					return false
				sent_bytes += message.size()
				sent_messages += 1
			ENetConnection.EVENT_DISCONNECT, ENetConnection.EVENT_ERROR:
				# Not closed yet: Godot discards a message, such as a refusal, that
				# is read in the same poll as the close which follows it.
				link.peer = null
				link.host.destroy()
				link.host = null
				link.ended = true
				link.deadline = Time.get_ticks_msec() + LINGER_MS
			_:
				break
	if link.host:
		link.host.flush()
	return true


func _open(link: Link) -> bool:
	link.host = ENetConnection.new()
	if link.host.create_host(1, 2) != OK:
		return false
	link.peer = link.host.connect_to_host("127.0.0.1", _server_port, 2)
	link.deadline = 0
	return link.peer != null


func _forward(link: Link, message: PackedByteArray) -> void:
	var channel := message[0]
	link.peer.send(channel, message.slice(1),
			ENetPacketPeer.FLAG_RELIABLE if channel == 0 else 0)


func _drop(link: Link) -> void:
	link.socket.close(-1)
	if link.peer:
		link.peer.peer_disconnect_now()
	if link.host:
		link.host.destroy()
