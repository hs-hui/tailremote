# TailRTC

**TailRTC** is an independent, pure C11 WebRTC host engine created by [Lewis Orton](https://lewiso.com/about) for [TailRemote](https://tailremote.com) to stream a Windows desktop directly to standard browsers (Chrome, Safari, Firefox). It is not a general-purpose WebRTC SDK.

## Feature Set Comparison

| Capability | Stock `libwebrtc` (`WebRTC.framework`) | `TailRTC` (Pure C11 Host Engine) |
|---|---|---|
| Standard browser interop (Chrome / Safari / Firefox) | Yes | **Yes** (SDP BUNDLE, dual-stack IPv4/IPv6 ICE/STUN, DTLS 1.2 + `use_srtp`, SRTP/SRTCP, RTP/RTCP, SCTP/DCEP) |
| Hardware H.264 / HEVC video **send** (WMF / NVENC) | Through C++ / Obj-C wrapper layers | **Direct zero-copy into pre-allocated 1024-slot C11 slab ring** |
| Weak-network repair & congestion control | Yes (NACK, RTX, PLI/FIR, TWCC/GCC, Pacer) | **Yes** (RFC 4585 NACK, RFC 4588 RTX, PLI/FIR, pure C11 TWCC/GCC Trendline BWE, token-bucket pacer) |
| System audio **send** (Opus) | Yes (`libopus`) | **Yes** (zero-dependency `TailOpus` on Windows + 64-slot priority audio ring) |
| Reliable ordered DataChannel (`input` / clipboard) | Yes (`dcSCTP` + Abseil, C++20) | **Yes** (pure C11 SCTP-over-DTLS + RFC 8832 DCEP, up to 262 KiB fragmented messages, CRC-32C, SACK/fast-rtx/T3) |
| Tailscale-only transport enforcement | Application-level SDP filtering | **C engine enforced** (`100.64.0.0/10`, `::ffff:100.64.0.0/106`, `fd7a:115c:a1e0::/48`) |
| Video/audio **receive**, SW codecs (VP8/VP9/AV1), NetEq, AEC3 | Yes (multi-MB) | **No** (a remote desktop host does not decode remote video or cancel mic echo) |
| Multi-party SFU/MCU, Simulcast/SVC, TURN relay | Yes | **No** (point-to-point over Tailscale / LAN) |
| Native footprint | **~12 MB** (stock `WebRTC.framework`) | **~325 KB** minimal Mbed TLS 3.6.4 + ~176 KB `CTailRTC`; **~500 KB** Windows `setup.exe` |

## Architecture & Module Map

```text
tailrtc/
├── include/tailrtc.h        # Minimal portable C11 ABI (Windows C++)
├── src/
│   ├── tailrtc.c            # Dual-stack UDP I/O thread, packet demux, pacing, NACK/RTX, renegotiation
│   ├── sdp.c                # Multi-m-section BUNDLE SDP offer parser & answer generator (RFC 8843)
│   ├── ice_stun.c           # Host ICE & STUN Binding (RFC 5389 IPv4/IPv6 XOR-MAPPED-ADDRESS, HMAC)
│   ├── dtls.c               # Mbed TLS 3.6.x DTLS 1.2 + RFC 5764 use_srtp exporter + WANT_WRITE buffer
│   ├── srtp_wrap.c          # Pure C11 RFC 3711 SRTP/SRTCP (AES-128-CTR + HMAC-SHA1 via Mbed TLS)
│   ├── rtp_rtcp.c           # RFC 6184 H.264, RFC 7798 HEVC, RFC 4588 RTX, RFC 8285 playout-delay/TWCC, RTCP SR/NACK/PLI
│   ├── bwe.c                # Pure C11 TWCC feedback parser + Trendline GCC bandwidth estimator
│   ├── sctp.c               # Pure C11 SCTP-over-DTLS (RFC 4960/9260) + DCEP (RFC 8832)
│   └── slab.c               # Pre-allocated 4-byte-aligned 1024-slot lock-free SPSC TX slab ring
└── tests/                   # 8 standalone C11 unit & adversarial tests (ASan + UBSan + Release)
```

## Building & Testing

Requires CMake 3.16+ and Visual Studio 2022 Build Tools. Build the minimal Mbed TLS 3.6.4 subset first:

```powershell
.\tailrtc\scripts\build_mbedtls_min.ps1 -Architecture x64
cmake -S tailrtc -B build-tailrtc -A x64
cmake --build build-tailrtc --config Release --parallel
ctest --test-dir build-tailrtc -C Release --output-on-failure
```

---

<sub>
Licensed under <a href="../LICENSE">AGPL-3.0</a> · Part of <a href="https://tailremote.com">TailRemote</a><br />
Built by <a href="https://lewiso.com/about">Lewis Orton</a>
</sub>
