#include "player_relay.hpp"

#include <algorithm>
#include <cstring>

#ifdef _WIN32
#include <winsock2.h>
#else
#include <fcntl.h>
#include <netinet/in.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

namespace gsf::net {
namespace {
#ifdef _WIN32
using Socket = SOCKET;
using Length = int;
const Socket kNoSocket = INVALID_SOCKET;
void closeSocket(Socket s) { closesocket(s); }
void setNonBlocking(Socket s) {
  u_long on = 1;
  ioctlsocket(s, FIONBIO, &on);
}
struct Startup {
  Startup() {
    WSADATA data;
    WSAStartup(MAKEWORD(2, 2), &data);
  }
};
#else
using Socket = int;
using Length = socklen_t;
constexpr Socket kNoSocket = -1;
void closeSocket(Socket s) { close(s); }
void setNonBlocking(Socket s) { fcntl(s, F_SETFL, fcntl(s, F_GETFL, 0) | O_NONBLOCK); }
struct Startup {};
#endif

constexpr size_t kMaxPacket = 2048;
constexpr int kPacketsPerTurn = 64;  // from one port before looking at the others
}  // namespace

PlayerRelay::PlayerRelay(uint16_t firstPort, size_t lanes) : lanes_(lanes) {
  [[maybe_unused]] static const Startup startup;
  uint16_t port = firstPort;
  for (Lane& lane : lanes_) {
    for (End& end : lane) {
      const Socket s = socket(AF_INET, SOCK_DGRAM, 0);
      sockaddr_in at{};
      at.sin_family = AF_INET;
      at.sin_port = htons(port++);
      if (s == kNoSocket) {
        ok_ = false;
        continue;
      }
      end.socket = static_cast<uintptr_t>(s);
      end.bound = true;
      setNonBlocking(s);
      if (bind(s, reinterpret_cast<const sockaddr*>(&at), sizeof at) != 0) ok_ = false;
    }
  }
  if (ok_) thread_ = std::thread([this] { run(); });
}

PlayerRelay::~PlayerRelay() {
  stopping_ = true;
  if (thread_.joinable()) thread_.join();
  for (Lane& lane : lanes_) {
    for (End& end : lane) {
      if (end.bound) closeSocket(static_cast<Socket>(end.socket));
    }
  }
}

void PlayerRelay::open(size_t lane, std::string playerName, std::string hostName) {
  if (lane >= lanes_.size()) return;
  const std::lock_guard lock(mutex_);
  Lane& l = lanes_[lane];
  for (End& end : l) end.address = end.port = 0;
  l[kPlayerEnd].name = std::move(playerName);
  l[kHostEnd].name = std::move(hostName);
}

void PlayerRelay::close(size_t lane) { open(lane, "", ""); }

// Is this a STUN binding request with the given user name (RFC 8489)?
bool PlayerRelay::isCheckFrom(const std::string& name, const uint8_t* data, size_t size) {
  constexpr uint8_t kMagic[] = {0x21, 0x12, 0xA4, 0x42};
  constexpr size_t kHeader = 20;
  constexpr int kUserName = 0x0006;
  if (name.empty() || size < kHeader || data[0] != 0 || data[1] != 1 || std::memcmp(data + 4, kMagic, 4) != 0) return false;
  for (size_t at = kHeader; at + 4 <= size;) {
    const int type = data[at] << 8 | data[at + 1];
    const size_t length = static_cast<size_t>(data[at + 2] << 8 | data[at + 3]);
    at += 4;
    if (length > size - at) return false;
    if (type == kUserName) return length == name.size() && std::memcmp(data + at, name.data(), length) == 0;
    at += (length + 3) / 4 * 4;
  }
  return false;
}

void PlayerRelay::run() {
  std::array<uint8_t, kMaxPacket> packet;
  while (!stopping_) {
    fd_set ready;
    FD_ZERO(&ready);
    Socket highest = 0;
    for (const Lane& lane : lanes_) {
      for (const End& end : lane) {
        FD_SET(static_cast<Socket>(end.socket), &ready);
        highest = std::max(highest, static_cast<Socket>(end.socket));
      }
    }
    timeval wait{0, 200'000};  // so that stopping is noticed
    if (select(static_cast<int>(highest) + 1, &ready, nullptr, nullptr, &wait) <= 0) continue;

    const std::lock_guard lock(mutex_);
    for (Lane& lane : lanes_) {
      for (size_t i = 0; i < 2; ++i) {
        End& from = lane[i];
        const End& to = lane[1 - i];
        if (!FD_ISSET(static_cast<Socket>(from.socket), &ready)) continue;
        for (int n = 0; n < kPacketsPerTurn; ++n) {
          sockaddr_in source{};
          Length sourceSize = sizeof source;
          const auto size = recvfrom(static_cast<Socket>(from.socket), reinterpret_cast<char*>(packet.data()), packet.size(), 0,
                                     reinterpret_cast<sockaddr*>(&source), &sourceSize);
          if (size < 0) break;
          if (source.sin_addr.s_addr != from.address || source.sin_port != from.port || from.address == 0) {
            if (!isCheckFrom(from.name, packet.data(), static_cast<size_t>(size))) continue;
            from.address = source.sin_addr.s_addr;
            from.port = source.sin_port;
          }
          if (to.address == 0) continue;  // the check is repeated until the other end is there
          sockaddr_in target{};
          target.sin_family = AF_INET;
          target.sin_addr.s_addr = to.address;
          target.sin_port = to.port;
          sendto(static_cast<Socket>(to.socket), reinterpret_cast<const char*>(packet.data()), static_cast<int>(size), 0,
                 reinterpret_cast<const sockaddr*>(&target), sizeof target);
        }
      }
    }
  }
}

}  // namespace gsf::net
