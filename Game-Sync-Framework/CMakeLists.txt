cmake_minimum_required(VERSION 3.24)
project(GameSyncFramework LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(GSF_NET "Build direct connections and the sample programs (downloads libdatachannel)" OFF)
option(GSF_SANITIZE "Build with address and undefined-behaviour sanitizers" OFF)

if(NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  message(WARNING "This project is developed and tested with Clang only.")
endif()
if(GSF_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all)
  add_link_options(-fsanitize=address,undefined)
endif()

if(MINGW)
  link_libraries(winpthread)
endif()

if(GSF_NET)
  include(FetchContent)
  set(NO_MEDIA ON CACHE INTERNAL "")
  set(NO_EXAMPLES ON CACHE INTERNAL "")
  set(NO_TESTS ON CACHE INTERNAL "")
  set(BUILD_SHARED_LIBS OFF CACHE INTERNAL "")
  # Mbed TLS is built from source, so Windows and Linux need nothing installed.
  set(USE_MBEDTLS ON CACHE INTERNAL "")
  set(ENABLE_PROGRAMS OFF CACHE INTERNAL "")
  set(ENABLE_TESTING OFF CACHE INTERNAL "")
  set(MBEDTLS_FATAL_WARNINGS OFF CACHE INTERNAL "")
  FetchContent_Declare(mbedtls
    GIT_REPOSITORY https://github.com/Mbed-TLS/mbedtls.git
    GIT_TAG v3.6.8
    GIT_SHALLOW ON
    PATCH_COMMAND ${CMAKE_COMMAND} -P ${CMAKE_CURRENT_SOURCE_DIR}/cmake/configure-mbedtls.cmake
    EXCLUDE_FROM_ALL SYSTEM)
  FetchContent_MakeAvailable(mbedtls)
  add_library(MbedTLS::MbedTLS INTERFACE IMPORTED GLOBAL)
  target_link_libraries(MbedTLS::MbedTLS INTERFACE mbedtls mbedx509 mbedcrypto)
  FetchContent_Declare(libdatachannel
    GIT_REPOSITORY https://github.com/paullouisageneau/libdatachannel.git
    GIT_TAG v0.25.0
    GIT_SHALLOW ON
    EXCLUDE_FROM_ALL SYSTEM)
  FetchContent_MakeAvailable(libdatachannel)
  set(UPNPC_BUILD_SHARED OFF CACHE INTERNAL "")
  set(UPNPC_BUILD_TESTS OFF CACHE INTERNAL "")
  set(UPNPC_BUILD_SAMPLE OFF CACHE INTERNAL "")
  FetchContent_Declare(miniupnpc
    GIT_REPOSITORY https://github.com/miniupnp/miniupnp.git
    GIT_TAG miniupnpc_2_3_5
    GIT_SHALLOW ON
    SOURCE_SUBDIR miniupnpc
    EXCLUDE_FROM_ALL SYSTEM)
  FetchContent_MakeAvailable(miniupnpc)
  if(MINGW)
    # Its SCTP library uses the min and max macros that this setting removes.
    target_compile_options(usrsctp PRIVATE -UNOMINMAX)
  endif()
endif()

# After the download, so that these apply only to this project.
if(MSVC)  # clang-cl
  add_compile_options(/W4)
else()
  add_compile_options(-Wall -Wextra -Wpedantic -Wconversion -Wno-sign-conversion -Wno-implicit-int-conversion)
endif()

add_library(gsf STATIC src/host.cpp src/client.cpp)
target_include_directories(gsf PUBLIC include)

add_library(factory STATIC games/factory/factory.cpp)
target_link_libraries(factory PUBLIC gsf)

add_library(cards STATIC games/cards/cards.cpp)
target_link_libraries(cards PUBLIC gsf)

add_library(goofspiel STATIC games/goofspiel/goofspiel.cpp)
target_link_libraries(goofspiel PUBLIC gsf)

if(GSF_NET)
  add_library(gsf_net STATIC net/certificates.cpp net/link.cpp net/router_port.cpp
              net/player_relay.cpp net/direct_host.cpp net/direct_client.cpp)
  target_link_libraries(gsf_net PUBLIC gsf datachannel-static PRIVATE libminiupnpc-static)
  target_include_directories(gsf_net SYSTEM PUBLIC ${libdatachannel_SOURCE_DIR}/deps/json/single_include)
  if(WIN32)
    target_link_libraries(gsf_net PRIVATE crypt32 ws2_32)
  endif()
  foreach(name gsf_host gsf_join)
    add_executable(${name} apps/${name}.cpp)
    target_link_libraries(${name} PRIVATE gsf_net factory)
  endforeach()
endif()

enable_testing()
foreach(name factory_test sync_test cards_test goofspiel_test)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE factory cards goofspiel)
  add_test(NAME ${name} COMMAND ${name})
endforeach()
