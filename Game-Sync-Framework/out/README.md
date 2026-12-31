# Build output

Git ignores everything here except this file and `.gitignore`.

| Folder | Contents |
| --- | --- |
| `export` | Games exported from Godot (`export_presets.cfg` points here; create the folder before exporting from a fresh clone) |
| `native` | SCons object files, records and test programs |
| `logs`, `notes` | Local logs and personal notes |

Some build files stay where their tools need them, and are ignored there:
`godot/framework-testing/bin`, `.godot`, `android`, `godot/native/godot-cpp`,
`godot/native/enet`, `node_modules` and CMake's `build` folders.
