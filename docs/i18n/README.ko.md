<div align="center">

<br />

<img src="../assets/logo.png" width="88" height="88" alt="TailRemote" />

# TailRemote

**가장 빠른 원격 데스크톱. Tailscale·LAN 기반 0.5 MB 네이티브 호스트 (Windows).**

**[네이티브 앱: iPad · Android · 데스크톱 & Steam Deck(Steam) · TestFlight 신청 →](https://tailremote.com/ko/apps)**

**[웹사이트](https://tailremote.com/ko)** &nbsp;·&nbsp; **[문서](https://tailremote.com/ko/docs)** &nbsp;·&nbsp; **[벤치마크 1위](https://tailremote.com/blog/fastest-remote-desktop-benchmark)** &nbsp;·&nbsp; **[후원](https://buymeacoffee.com/lewisorton)**

<sub>
<a href="../../README.md">English</a> ·
<b>한국어</b>
</sub>

<br /><br />


</div>

<br />

> 최신 브라우저는 이미 WebRTC 위에서 하드웨어 HEVC 디코딩을 지원하고, 기기 간에는 암호화된 WireGuard 터널이 있습니다. 그럼에도 원격 데스크톱 소프트웨어는 여전히 100 MB짜리 Electron 클라이언트, 클라우드 계정, 제3자 릴레이를 요구합니다.
>
> **TailRemote는 그 빈자리를 채우는 0.5 MB 네이티브 호스트입니다.** Windows에 설치하고 PC, iPad, 스마트폰 브라우저에서 링크를 열거나 QR 코드를 스캔하면 최대 120fps P2P로 바로 연결됩니다.

<br />

## 빠른 시작

AI 에이전트에게 설치를 맡겨 보세요:

```text
https://tailremote.com/SKILL.md 를 읽고 이 컴퓨터에 TailRemote를 설치해 주세요.
```

또는 기존 방식대로 직접 설치하려면:

| 플랫폼 | 요구 사항 | 직접 다운로드 |
| :--- | :--- | :--- |
| **Windows** | Windows 10 / 11 (x64) | [TailRemote-windows-x64-setup.exe](https://github.com/LewisOrton/tailremote/releases/latest/download/TailRemote-windows-x64-setup.exe) (0.53 MB) · [포터블 .zip](https://github.com/LewisOrton/tailremote/releases/latest/download/TailRemote-windows-x64.zip) · [R2 미러](https://dl.tailremote.com/releases/latest/TailRemote-windows-x64-setup.exe) |

1. **호스트 설치** - Windows는 단일 설치 파일을 실행합니다([windows/README.md](../../windows/README.md) 참고).
2. **HTTPS 인증서 활성화** - [Tailscale 관리 콘솔](https://login.tailscale.com/admin/dns)에서 HTTPS 인증서를 켜거나, 로컬 LAN·Headscale·NetBird·ZeroTier·자체 WireGuard 환경에서는 **LAN / VPN** 모드로 전환하세요.
3. **연결** - 아무 브라우저에서 `https://<your-machine>.ts.net:7443`을 열거나 TailRemote 창의 QR 코드를 스캔하세요. TailRemote 뷰어 앱은 필요 없습니다(Tailscale 모드에서는 기기가 tailnet에 연결되어 있어야 하며 LAN / VPN 모드에서는 바로 열 수 있습니다).

> **엄격한 Tailscale 권한 / 방화벽 환경:** 웹 UI는 `tcp:7443`을, WebRTC 미디어는 임시 P2P UDP(`udp:*`)를 사용합니다. ICE가 `checking`에서 멈추지 않도록 뷰어에서 호스트로의 두 통신을 모두 허용하세요.

<br />

## 비교

<details>
<summary>전체 텍스트 비교표 보기</summary>

| | **TailRemote** | TeamViewer | RustDesk | Parsec | Moonlight + Sunshine |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **브라우저 뷰어（앱 설치 불필요）** | **모든 브라우저** | 유료 / 계정 | Pro / 미리 보기 | Chromium（Windows 호스트） | 미지원 |
| **호스트 크기** | **~0.5 MB** (Win) | 65–200 MB | 26–89 MB | 설치 후 50–120 MB（다운로더 3–5 MB） | 10–43 MB (Sunshine) |
| **계정 불필요 / 유료 제한 없음** | **지원** (AGPL-3.0, P2P) | 유료 / 팝업 | **지원** (자체 호스팅) | 계정 / Warp 유료 | **지원** |
| **120fps 하드웨어 HEVC** | **지원** | 미지원 (최대 60fps) | **지원** | **지원** | **지원** |
| **가상 디스플레이 + 해상도 맞춤** | **지원** (Win) | 유료 / 제한적 | Windows만 | Windows（추가 기능 유료） | 외부 VDD |
| **원격 잠금 해제（잠금 / UAC）** | **지원** | **지원** | **지원** | **지원** | **지원** |
| **에이전트 친화적** | **지원** (CLI + `SKILL.md`) | 미지원 | 미지원 | 미지원 | 미지원 |
| **HDR10 스트리밍** | **지원** (Windows) | 미지원 | 미지원 | 미지원 | **지원** |
| **임시 원격 지원（VPN 불필요）** | 미지원 | **지원** | **지원** | 계정 | 미지원 |
| **4:4:4 크로마** | 미지원 (4:2:0) | 미지원 | **지원** | 유료（Warp） | **지원** |
| **게임패드** | 미지원 | 미지원 | 미지원 | **지원** | **지원** |

</details>

<br />

## 아키텍처 및 내부 구조

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/arch-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="../assets/arch-light.svg" />
  <img src="../assets/arch-dark.svg" width="900" alt="TailRemote 제로 릴레이 P2P 아키텍처: 별도 클라우드 서버 없이 모든 브라우저가 Tailscale WireGuard 또는 LAN을 통해 Windows·Linux 호스트에 WebRTC DTLS/SRTP로 직접 연결" />
</picture>
<br /><br />
</div>

<br />

- **자체 순수 C WebRTC 엔진(`TailRTC`)** - 거대한 Google `libwebrtc`를 경량 C11 스택([`tailrtc/`](../../tailrtc/README.md))으로 대체하여 하드웨어 HEVC/H.264(NVENC, AMF, QuickSync), Opus 오디오(내장 `TailOpus`), 혼잡 제어, 데이터 채널을 지원합니다.
- **제로 프레임워크 네이티브 호스트** - OS 네이티브 API로 직접 구현했습니다. 순수 Win32/Direct2D + Winsock2(`0.53 MB` 설치 파일)이며 WebView, FFmpeg, 외부 DLL이 없습니다.
- **데스크톱과 터치 모두에 최적화** - Windows에서는 프레임 없는 독립 앱 창으로, 모바일·태블릿에서는 부드러운 로컬 커서, 한 손으로 길게 눌러 드래그하는 플로팅 터치 컨트롤, OS 맞춤 보조키(`⌘ ⌃ ⌥ ⇧` / `Ctrl Win Alt`), **`Maxxing`** / **`Data Saver`** 스트림 모드, 3영역 드래그 앤 드롭 파일 전송(**다운로드**, **바탕 화면**, **클립보드**)을 제공합니다.
- **가상 디스플레이 및 원격 잠금 해제** - Windows에서는 SHA-256 검증이 포함된 오픈소스 VDD를 원클릭 설치합니다. 잠금 화면과 UAC 입력은 로컬 전용 초소형 Windows 서비스로 안전하게 처리합니다.

<br />

## CLI 및 AI 에이전트 자동화

Windows는 사람과 AI 에이전트가 바로 읽을 수 있는 일반 텍스트 출력의 `tailremote` CLI를 제공합니다(자세한 내용은 [SKILL.md](../../SKILL.md)):

```sh
tailremote start                                            # 호스트를 조용히 시작하고 URL 출력
tailremote status                                          # URL, 디스플레이, 권한, 세션 및 온라인 피어 조회
tailremote wake <peer|mac>                                 # LAN 또는 Tailnet 릴레이로 절전 중인 피어 깨우기 (Windows)
tailremote stop                                            # 호스트 중지
```

<details>
<summary><b>소스에서 빌드 및 개발</b></summary>

<br />

```sh
# Windows (CMake 3.24+ / Visual Studio 2022 Build Tools)
.\windows\build.ps1 -Architecture x64
```

벤치마크, E2E 테스트 방법은 **[docs/DEVELOPMENT.md](../DEVELOPMENT.md)**를 참고하세요.

</details>

<br />

## 철학

TailRemote는 클린룸 방식으로 유지되는 **오픈소스 프로젝트**이지만 외부 코드 기여(Open Contribution)는 받지 않습니다. 외부 Pull Request나 코드 패치·구현 제안은 받지 않으며(외부 PR은 자동으로 닫힙니다), 재현 단계가 포함된 명확한 버그 리포트, 테스트 케이스, `tailremote status`를 포함한 실제 환경 진단 정보, 기능 및 설계 방향 제안을 [Issue](https://github.com/LewisOrton/tailremote/issues)로 남겨 주시면 큰 도움이 됩니다.

<br />

## 후원하기

TailRemote가 유료 원격 데스크톱 구독을 대체하거나 도움이 되었다면 앞으로의 개발을 응원해 주세요:

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20TailRemote-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=000000)](https://buymeacoffee.com/lewisorton)

---

<div align="center">

<sub>
<a href="../../LICENSE">AGPL-3.0</a> 라이선스 · <a href="../../SECURITY.md">보안</a> · <a href="../../THIRD_PARTY_LICENSES.md">서드파티 라이선스</a> · Tailscale Inc.와 제휴 관계가 아닙니다<br />
Built by <a href="https://lewiso.com/about">Lewis Orton</a> · <a href="https://buymeacoffee.com/lewisorton">후원하기</a>
</sub>

</div>
