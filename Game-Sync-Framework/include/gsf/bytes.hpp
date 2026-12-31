// Compact, bounds-checked binary encoding shared by every message and save file.
#pragma once
#include <cstdint>
#include <cstring>
#include <span>
#include <string>
#include <string_view>
#include <vector>

namespace gsf {

using Bytes = std::vector<uint8_t>;
using ByteView = std::span<const uint8_t>;

class Writer {
 public:
  void u8(uint8_t v) { out_.push_back(v); }
  // Variable-length integer: small numbers take one byte.
  void uint(uint64_t v) {
    while (v >= 0x80) {
      out_.push_back(static_cast<uint8_t>(v) | 0x80);
      v >>= 7;
    }
    out_.push_back(static_cast<uint8_t>(v));
  }
  void sint(int64_t v) { uint((static_cast<uint64_t>(v) << 1) ^ static_cast<uint64_t>(v >> 63)); }
  void u32(uint32_t v) {
    for (int i = 0; i < 4; ++i) out_.push_back(static_cast<uint8_t>(v >> (8 * i)));
  }
  void raw(ByteView v) { out_.insert(out_.end(), v.begin(), v.end()); }
  void blob(ByteView v) {
    uint(v.size());
    raw(v);
  }
  void str(std::string_view v) { blob({reinterpret_cast<const uint8_t*>(v.data()), v.size()}); }

  size_t size() const { return out_.size(); }
  const Bytes& bytes() const { return out_; }
  Bytes take() { return std::move(out_); }

 private:
  Bytes out_;
};

// Reads untrusted input. After any failed read, ok() is false and every later
// read returns zero or empty, so callers can check once at the end.
class Reader {
 public:
  explicit Reader(ByteView in) : in_(in) {}

  uint8_t u8() { return need(1) ? in_[pos_++] : 0; }
  uint64_t uint() {
    uint64_t v = 0;
    for (int shift = 0; shift < 64; shift += 7) {
      if (!need(1)) return 0;
      const uint8_t b = in_[pos_++];
      if (shift == 63 && b > 1) break;  // would overflow 64 bits
      v |= static_cast<uint64_t>(b & 0x7f) << shift;
      if (!(b & 0x80)) return v;
    }
    ok_ = false;
    return 0;
  }
  int64_t sint() {
    const uint64_t v = uint();
    return static_cast<int64_t>((v >> 1) ^ (~(v & 1) + 1));
  }
  uint32_t u32() {
    if (!need(4)) return 0;
    uint32_t v = 0;
    for (int i = 0; i < 4; ++i) v |= static_cast<uint32_t>(in_[pos_++]) << (8 * i);
    return v;
  }
  ByteView raw(size_t n) {
    if (!need(n)) return {};
    const ByteView v = in_.subspan(pos_, n);
    pos_ += n;
    return v;
  }
  ByteView blob(size_t maxSize = SIZE_MAX) {
    const uint64_t n = uint();
    if (n > maxSize || n > remaining()) {
      ok_ = false;
      return {};
    }
    return raw(static_cast<size_t>(n));
  }
  std::string str(size_t maxSize) {
    const ByteView v = blob(maxSize);
    return {reinterpret_cast<const char*>(v.data()), v.size()};
  }

  bool ok() const { return ok_; }
  void fail() { ok_ = false; }
  size_t remaining() const { return ok_ ? in_.size() - pos_ : 0; }
  // True when the whole message was read without error.
  bool done() const { return ok_ && pos_ == in_.size(); }

 private:
  bool need(size_t n) {
    if (ok_ && in_.size() - pos_ >= n) return true;
    ok_ = false;
    return false;
  }
  ByteView in_;
  size_t pos_ = 0;
  bool ok_ = true;
};

// FNV-1a folded to 32 bits. It detects accidental differences; it is not a
// defence against deliberate tampering.
inline uint32_t hashBytes(ByteView data) {
  uint64_t h = 14695981039346656037ull;
  for (const uint8_t b : data) {
    h ^= b;
    h *= 1099511628211ull;
  }
  return static_cast<uint32_t>(h ^ (h >> 32));
}

}  // namespace gsf
