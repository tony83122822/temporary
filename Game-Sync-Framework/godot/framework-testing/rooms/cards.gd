extends Node3D
## The card table for turn-based rooms, on Card3D. It never changes the game
## itself: a dragged card is asked for, and the next view from the referee says
## where every card is.
##
## Command line (after "--"): --backend=firebase|cloudflare|oracle --server=local|online
## --name=NAME, then --host [--game=ID --seats=N] or --join=CODE

const RoomSession := preload("res://rooms/room_session.gd")
const Backends := preload("res://rooms/backends.gd")
const NetCard := preload("res://addons/card_3d/examples/online/net_card.gd")

const BACKENDS := ["firebase", "cloudflare", "oracle"]
const PLACES := ["local", "online"]
const GAMES := ["crazy_eights", "goofspiel"]
const SUITS := "CDHS"
const RANKS := "A23456789TJQK"
const SUIT_NAMES := ["clubs", "diamonds", "hearts", "spades"]

var session: RoomSession
var table := CardTable3D.new()
var hand: CardZone3D
var pile: CardZone3D  # Crazy Eights: the discard pile. Goofspiel: our bid.
var prize: CardZone3D  # Crazy Eights: the deck. Goofspiel: the prize.

var _others: Array[CardZone3D] = []
var _cards := {}  # "7H" -> NetCard, for cards whose face we know
var _asked := ""  # card dragged to the pile and not yet answered

var _menu := VBoxContainer.new()
var _backend := OptionButton.new()
var _place := OptionButton.new()
var _game := OptionButton.new()
var _seats := SpinBox.new()
var _name := LineEdit.new()
var _code := LineEdit.new()
var _suit_choice := HBoxContainer.new()
var _status := Label.new()


func _ready() -> void:
	_build_table()
	_build_menu()
	var options := {}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=")
		options[parts[0]] = parts[1] if parts.size() > 1 else ""
	select(options.get("backend", "firebase"), options.get("server", "local"), options.get("game", GAMES[0]))
	_seats.value = int(options.get("seats", "2"))
	_name.text = options.get("name", "player")
	_code.text = options.get("join", "")
	if options.has("host"):
		host_room()
	elif options.has("join"):
		join_room()


func select(backend: String, where: String, game: String) -> void:
	_backend.select(maxi(0, BACKENDS.find(backend)))
	_place.select(maxi(0, PLACES.find(where)))
	_game.select(maxi(0, GAMES.find(game)))


func host_room() -> void:
	if not _new_session():
		return
	var why := await session.host(GAMES[_game.selected], int(_seats.value), _name.text)
	_opened(why, "Room %s. Waiting for players..." % session.code)


func join_room() -> void:
	if not _new_session():
		return
	var why := await session.join(_code.text, _name.text)
	_opened(why, "Joined. Waiting for the game to start...")


func leave_room() -> void:
	if session:
		var old := session
		session = null
		await old.leave()
		old.queue_free()
	for zone: CardZone3D in [hand, pile, prize] + _others:
		zone.clear()
	_cards.clear()
	_asked = ""
	_suit_choice.hide()
	_menu.show()


func _new_session() -> bool:
	var backend: String = BACKENDS[_backend.selected]
	var where: String = PLACES[_place.selected]
	if session:
		return false
	if not Backends.is_set_up(backend, where):
		_status.text = "No %s server is set up for %s: see rooms/backends.gd" % [where, backend]
		return false
	session = RoomSession.new()
	session.store = Backends.create(backend, where)
	add_child(session)
	session.updated.connect(_show)
	session.closed.connect(func(why: String) -> void: _status.text = why)
	_menu.hide()
	_status.text = "Connecting..."
	return true


func _opened(why: String, waiting_text: String) -> void:
	if why != "":
		await leave_room()
		_status.text = why
	elif session and not session.state.get("started", false):
		_status.text = waiting_text


# --- Showing a view ---

func _show(state: Dictionary) -> void:
	if not state.started:
		_status.text = "Room %s. Players: %s" % [session.code, ", ".join(PackedStringArray(state.players.filter(
				func(n: String) -> bool: return n != "")))]
		return
	var view: Dictionary = state.view
	var is_eights: bool = state.game == "crazy_eights"
	if not session.waiting:
		_asked = ""
	var in_hand: Array = view.hand.filter(func(card: String) -> bool: return card != _asked)
	var on_pile: Array = [view.top] if is_eights else ([view.mine] if view.mine != "" else [])
	if _asked != "":
		on_pile.append(_asked)

	table.cancel_drag()
	_arrange(hand, in_hand)
	_arrange(pile, on_pile)
	if is_eights:
		_fill_backs(prize, mini(view.deck, 8))
	else:
		_arrange(prize, [view.prize] if view.prize != "" else [])
	_drop_unused(in_hand + on_pile + ([] if is_eights or view.prize == "" else [view.prize]))

	var opponent := 0
	for n in state.players.size():
		if n == view.seat:
			continue
		var count: int = view.counts[n] if is_eights else view.deck - int(view.ready[n])
		_fill_backs(_others[opponent], count)
		opponent += 1

	pile.rules.allow_drop = _can_play()
	_status.text = _describe(state)


func _arrange(zone: CardZone3D, names: Array) -> void:
	for card_name: String in names:
		if not _cards.has(card_name):
			_cards[card_name] = NetCard.new(SUITS.find(card_name[1]) * 13 + RANKS.find(card_name[0]))
		var card: NetCard = _cards[card_name]
		card.is_asking = card_name == _asked
		if zone.get_card_index(card) < 0:
			zone.add_card(card)


func _drop_unused(wanted: Array) -> void:
	for card_name: String in _cards.keys():
		if wanted.has(card_name):
			continue
		var card: NetCard = _cards[card_name]
		for zone: CardZone3D in [hand, pile, prize]:
			if zone.get_card_index(card) >= 0:
				zone.remove_cards([card])
		card.queue_free()
		_cards.erase(card_name)


## Cards whose faces we do not know.
func _fill_backs(zone: CardZone3D, count: int) -> void:
	while zone.get_card_count() < count:
		zone.add_card(NetCard.new())
	while zone.get_card_count() > count:
		var card := zone.get_card(-1)
		zone.remove_cards([card])
		card.queue_free()


func _can_play() -> bool:
	if not session or session.waiting or not session.state.get("started", false):
		return false
	var view: Dictionary = session.state.view
	if view.winner != -1:
		return false
	return view.turn == view.seat if session.state.game == "crazy_eights" else view.mine == ""


func _describe(state: Dictionary) -> String:
	var view: Dictionary = state.view
	var names: Array = state.players
	var lines := PackedStringArray(["Room %s  (%s)" % [session.code, names[view.seat]]])
	if view.winner != -1:
		lines.append("A draw." if view.winner == -2 else "%s wins!" % names[view.winner])
	elif state.game == "crazy_eights":
		var turn: String = "Your turn" if view.turn == view.seat else "%s is playing" % names[view.turn]
		lines.append("%s. Suit to match: %s. Cards: %s" % [turn, SUIT_NAMES[SUITS.find(view.suit)],
				", ".join(range(names.size()).map(func(n: int) -> String: return "%s %d" % [names[n], view.counts[n]]))])
	else:
		lines.append("Round %d. %s" % [view.round, ", ".join(range(names.size()).map(func(n: int) -> String:
				return "%s %d%s" % [names[n], view.scores[n], " (bid)" if view.ready[n] else ""]))])
		if view.last.prize != "":
			var won: String = "nobody" if view.last.winner < 0 else names[view.last.winner]
			lines.append("Last round: %s for %s, bids %s" % [view.last.prize, won, " ".join(view.last.bids)])
	if not state.ack.ok:
		lines.append("That move is not allowed.")
	return "\n".join(lines)


# --- The player's moves ---

func _on_cards_moved(move: CardMove) -> void:
	if move.to_zone != pile or move.from_zone == pile:
		return
	var card: NetCard = move.cards[0]
	_asked = RANKS[card.id % 13] + SUITS[card.id / 13]
	card.is_asking = true
	pile.rules.allow_drop = false
	if session.state.game == "goofspiel":
		session.submit("bid " + _asked)
	elif _asked[0] == "8":
		_suit_choice.show()  # the eight waits on the pile until a suit is named
	else:
		session.submit("play " + _asked)


func _name_suit(suit: String) -> void:
	_suit_choice.hide()
	if session and _asked != "":
		session.submit("play %s %s" % [_asked, suit])


func _on_deck_clicked(_zone: CardZone3D) -> void:
	if session and session.state.get("game", "") == "crazy_eights" and _can_play() and _asked == "":
		session.submit("draw")


# --- Building the scene ---

func _build_table() -> void:
	var camera := Camera3D.new()
	camera.transform = Transform3D(Basis(Vector3.RIGHT, -0.94), Vector3(0, 16, 13.5))
	camera.fov = 50.0
	add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-1.2, 0.3, 0)
	sun.light_energy = 0.7
	add_child(sun)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color(0.07, 0.11, 0.2)
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color.WHITE
	environment.environment.ambient_light_energy = 0.55
	add_child(environment)
	var felt := MeshInstance3D.new()
	felt.mesh = PlaneMesh.new()
	felt.mesh.size = Vector2(60, 40)
	felt.mesh.material = StandardMaterial3D.new()
	felt.mesh.material.albedo_color = Color(0.15, 0.25, 0.43)
	felt.position.y = -0.04
	add_child(felt)

	add_child(table)
	var flat := Basis(Vector3.RIGHT, -PI / 2.0)
	hand = _zone(CardFanLayout.new(), Transform3D(Basis(Vector3.RIGHT, -0.8), Vector3(0, 3.2, 7.4)))
	pile = _zone(CardPileLayout.new(), Transform3D(flat, Vector3(2.2, 0, -0.6)))
	prize = _zone(CardPileLayout.new(), Transform3D(flat, Vector3(-2.2, 0, -0.6)))
	pile.drop_margin = 1.0
	hand.rules.allow_drop = false
	pile.rules.allow_drag = false
	prize.rules.allow_drag = false
	prize.rules.allow_drop = false
	for i in 4:
		var row := CardRowLayout.new()
		row.max_width = 6.0
		row.gap = -1.9
		var other := _zone(row, Transform3D(flat, Vector3([0.0, -9.0, 9.0, -16.0][i], 0, -5.6)))
		other.rules.allow_drag = false
		other.rules.allow_drop = false
		_others.append(other)
	table.cards_moved.connect(_on_cards_moved)
	prize.clicked.connect(_on_deck_clicked)


func _zone(layout: CardZoneLayout, at: Transform3D) -> CardZone3D:
	var zone := CardZone3D.new()
	zone.layout = layout
	zone.rules = CardZoneRules.new()
	zone.transform = at
	table.add_child(zone)
	return zone


func _build_menu() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	_status.position = Vector2(300, 10)
	_status.add_theme_constant_override("outline_size", 6)
	_status.add_theme_color_override("font_outline_color", Color.BLACK)
	ui.add_child(_status)

	var side := VBoxContainer.new()
	side.position = Vector2(10, 10)
	side.custom_minimum_size.x = 260
	ui.add_child(side)
	side.add_child(_menu)
	for label: String in ["Firebase", "Cloudflare", "Oracle"]:
		_backend.add_item(label)
	for label: String in ["Local emulator", "Online"]:
		_place.add_item(label)
	for label: String in ["Crazy Eights (turns)", "Goofspiel (secret bids)"]:
		_game.add_item(label)
	_seats.min_value = 2
	_seats.max_value = 5
	_seats.prefix = "players"
	_name.placeholder_text = "your name"
	_name.max_length = 32
	_code.placeholder_text = "room code"
	_code.max_length = 6
	for control: Control in [_backend, _place, _name, _game, _seats, _button("Host a room", host_room),
			_code, _button("Join by code", join_room)]:
		_menu.add_child(control)

	for i in 4:
		_suit_choice.add_child(_button(SUIT_NAMES[i], _name_suit.bind(SUITS[i])))
	_suit_choice.hide()
	side.add_child(_suit_choice)
	side.add_child(_button("Leave room", leave_room))
	side.add_child(_button("Back to real-time demo", func() -> void:
		await leave_room()
		get_tree().change_scene_to_file("res://main.tscn")))


func _button(text: String, pressed: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(pressed)
	return button
