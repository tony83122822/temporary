#include <gdextension_interface.h>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/godot.hpp>

#include "gsf_client.hpp"
#include "gsf_turn_game.hpp"

using namespace godot;

namespace {
void initialize(ModuleInitializationLevel level) {
  if (level != MODULE_INITIALIZATION_LEVEL_SCENE) return;
  GDREGISTER_CLASS(GsfClient);
  GDREGISTER_CLASS(GsfTurnGame);
}
void terminate(ModuleInitializationLevel) {}
}  // namespace

extern "C" GDExtensionBool GDE_EXPORT gsf_library_init(GDExtensionInterfaceGetProcAddress getProcAddress,
                                                       const GDExtensionClassLibraryPtr library,
                                                       GDExtensionInitialization* initialization) {
  GDExtensionBinding::InitObject init(getProcAddress, library, initialization);
  init.register_initializer(initialize);
  init.register_terminator(terminate);
  init.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
  return init.init();
}
