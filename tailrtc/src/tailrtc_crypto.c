#include "tailrtc_internal.h"

#include <limits.h>

#include <mbedtls/md.h>
#include <mbedtls/platform_util.h>

int tailrtc_random_bytes(uint8_t *out, size_t len)
{
    return tailrtc_cng_random(NULL, out, len) == 0 ? 0 : -1;
}

void tailrtc_zeroize(void *buf, size_t len)
{
    if (!buf || len == 0u) {
        return;
    }
    mbedtls_platform_zeroize(buf, len);
}

int tailrtc_hmac_sha1(const uint8_t *key, size_t key_len,
                      const uint8_t *data, size_t data_len,
                      uint8_t out[20])
{
    if (!key || !data || !out) {
        return -1;
    }
    const mbedtls_md_info_t *md = mbedtls_md_info_from_type(MBEDTLS_MD_SHA1);
    if (!md) {
        return -1;
    }
    return mbedtls_md_hmac(md, key, key_len, data, data_len, out) == 0 ? 0 : -1;
}

int tailrtc_hmac_sha256(const uint8_t *key, size_t key_len,
                        const uint8_t *data, size_t data_len,
                        uint8_t out[32])
{
    if (!key || !data || !out) {
        return -1;
    }
    const mbedtls_md_info_t *md = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
    if (!md) {
        return -1;
    }
    return mbedtls_md_hmac(md, key, key_len, data, data_len, out) == 0 ? 0 : -1;
}
