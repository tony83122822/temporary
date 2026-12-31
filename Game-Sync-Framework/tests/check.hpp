// Minimal test support: each test program is a list of named functions.
#pragma once
#include <cstdio>
#include <cstdlib>

#define CHECK(cond)                                                          \
  do {                                                                       \
    if (!(cond)) {                                                           \
      std::fprintf(stderr, "%s:%d: CHECK(%s) failed\n", __FILE__, __LINE__, #cond); \
      std::exit(1);                                                          \
    }                                                                        \
  } while (0)

#define RUN(test)                      \
  do {                                 \
    test();                            \
    std::printf("ok  %s\n", #test);    \
  } while (0)
