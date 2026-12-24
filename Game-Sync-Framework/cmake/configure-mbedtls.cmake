# WebRTC encrypts with DTLS-SRTP key export, which Mbed TLS leaves off by default.
set(file include/mbedtls/mbedtls_config.h)
file(READ ${file} text)
string(REPLACE "//#define MBEDTLS_SSL_DTLS_SRTP" "#define MBEDTLS_SSL_DTLS_SRTP" text "${text}")
file(WRITE ${file} "${text}")
