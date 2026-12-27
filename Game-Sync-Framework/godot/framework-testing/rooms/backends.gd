extends RefCounted
## Where the rooms live. "local" is the emulators on this computer. Fill in
## "online" after deploying (rooms/README.md). A Firebase web API key only names
## the project; the database rules are what protect the data.

const FirebaseStore := preload("res://rooms/firebase_store.gd")
const CloudflareStore := preload("res://rooms/cloudflare_store.gd")

const SERVERS := {
	"firebase": {
		"local": {
			"auth_url": "http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1",
			"token_url": "http://127.0.0.1:9099/securetoken.googleapis.com/v1",
			"database_url": "http://127.0.0.1:9000",
			"namespace": "demo-gsf-default-rtdb",
			"api_key": "local",
		},
		"online": {
			"auth_url": "https://identitytoolkit.googleapis.com/v1",
			"token_url": "https://securetoken.googleapis.com/v1",
			"database_url": "",  # https://YOUR-PROJECT-default-rtdb.REGION.firebasedatabase.app
			"namespace": "",
			"api_key": "",
		},
	},
	"cloudflare": {
		"local": {"url": "ws://127.0.0.1:8787"},
		"online": {"url": ""},  # wss://gsf-rooms.YOUR-NAME.workers.dev
	},
}


static func is_set_up(backend: String, where: String) -> bool:
	var server: Dictionary = SERVERS[backend][where]
	return server.get("url", server.get("database_url", "")) != ""


static func create(backend: String, where: String) -> Node:
	var server: Dictionary = SERVERS[backend][where]
	return FirebaseStore.new(server) if backend == "firebase" else CloudflareStore.new(server)
