cmake_minimum_required(VERSION 3.24)
project(GameSyncFramework CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(GSF_SANITIZE "Build with address and undefined-behaviour sanitizers" OFF)

if(NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  message(WARNING "This project is developed and tested with Clang only.")
endif()
if(MSVC)  # clang-cl
  add_compile_options(/W4)
else()
  add_compile_options(-Wall -Wextra -Wpedantic -Wconversion -Wno-sign-conversion -Wno-implicit-int-conversion)
endif()
if(GSF_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all)
  add_link_options(-fsanitize=address,undefined)
endif()

if(MINGW)
  link_libraries(winpthread)
endif()

add_library(gsf STATIC src/host.cpp src/client.cpp)
target_include_directories(gsf PUBLIC include)

add_library(factory STATIC games/factory/factory.cpp)
target_link_libraries(factory PUBLIC gsf)

add_library(cards STATIC games/cards/cards.cpp)
target_link_libraries(cards PUBLIC gsf)

enable_testing()
foreach(name factory_test sync_test cards_test)
  add_executable(${name} tests/${name}.cpp)
  target_link_libraries(${name} PRIVATE factory cards)
  add_test(NAME ${name} COMMAND ${name})
endforeach()
