extends Node
## One room of a shared database. Both backends offer these calls and enforce
## the same access rules; everything above them is backend-neutral.
##
## Paths: "meta", "inbox", "inbox/s0".."s4", "views/s0".."s4".

## The whole value at a watched path, after each change. Null once it is gone.
signal changed(path: String, value: Variant)
## The connection cannot be used any more.
signal failed(why: String)

var uid := ""


## Signs in and opens the room with this code. Returns false if that fails.
func open(_room: String) -> bool:
	return false


## Returns {"ok": bool, "value": Variant}.
func fetch(_path: String) -> Dictionary:
	return {"ok": false, "value": null}


## Writes several paths at once: all of them, or none.
func update(_values: Dictionary) -> bool:
	return false


## Deletes the room. Only its host may.
func remove_room() -> bool:
	return false


func watch(_path: String) -> bool:
	return false


func close() -> void:
	pass
