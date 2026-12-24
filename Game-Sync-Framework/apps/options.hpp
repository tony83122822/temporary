// Reads "--name value" and "--flag" command-line options.
#pragma once
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>

inline std::map<std::string, std::string> readOptions(int argc, char** argv, const std::string& usage) {
  std::map<std::string, std::string> options;
  for (int i = 1; i < argc; ++i) {
    const std::string name = argv[i];
    if (!name.starts_with("--") || usage.find(name) == std::string::npos) {
      std::fprintf(stderr, "Unknown option %s\n%s", name.c_str(), usage.c_str());
      std::exit(2);
    }
    const bool hasValue = i + 1 < argc && std::string(argv[i + 1]).rfind("--", 0) != 0;
    options[name.substr(2)] = hasValue ? argv[++i] : "yes";
  }
  return options;
}

inline std::string get(const std::map<std::string, std::string>& o, const std::string& name, const std::string& other) {
  const auto it = o.find(name);
  return it == o.end() ? other : it->second;
}
