#include <fstream>
#include <iterator>

#include "link.hpp"

#ifdef _WIN32
#include <windows.h>
// wincrypt.h must follow windows.h.
#include <wincrypt.h>
#endif

namespace gsf::net {
namespace {
std::string load() {
  std::string pem;
#ifdef _WIN32
  const HCERTSTORE store = CertOpenSystemStoreA(0, "ROOT");
  if (!store) return pem;
  for (const CERT_CONTEXT* c = nullptr; (c = CertEnumCertificatesInStore(store, c)) != nullptr;) {
    DWORD size = 0;
    if (!CryptBinaryToStringA(c->pbCertEncoded, c->cbCertEncoded, CRYPT_STRING_BASE64HEADER, nullptr, &size)) continue;
    std::string text(size, '\0');
    if (!CryptBinaryToStringA(c->pbCertEncoded, c->cbCertEncoded, CRYPT_STRING_BASE64HEADER, text.data(), &size)) continue;
    text.resize(size);
    pem += text;
  }
  CertCloseStore(store, 0);
#else
  for (const char* path : {"/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt", "/etc/ssl/cert.pem"}) {
    std::ifstream file(path, std::ios::binary);
    if (!file) continue;
    pem.assign(std::istreambuf_iterator<char>(file), {});
    break;
  }
#endif
  return pem;
}
}  // namespace

const std::string& trustedCertificates() {
  static const std::string pem = load();
  return pem;
}

}  // namespace gsf::net
