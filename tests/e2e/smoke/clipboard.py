"""Clipboard roundtrip, paste sync and native format restoration."""

from __future__ import annotations

import base64
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

from . import CheckResult, is_loopback_url
from .cdp import CDPClient


_SMOKE_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


def _read_local_os_clipboard() -> dict[str, Any] | None:
    """Read native OS clipboard formats (text, html, png, file paths) on local hosts."""
    system = platform.system()
    try:
        ps = (
            "$ErrorActionPreference = 'Stop';"
            "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8;"
            "[Console]::InputEncoding = [System.Text.Encoding]::UTF8;"
            "Add-Type -AssemblyName System.Windows.Forms;"
            "Add-Type -AssemblyName System.Drawing;"
            "$dataObj = [System.Windows.Forms.Clipboard]::GetDataObject();"
            "$fmts = if ($null -ne $dataObj) { @($dataObj.GetFormats($false)) } else { @() };"
            "$allowed = @('Text','UnicodeText','OEMText','System.String','Locale','HTML Format','PNG','Bitmap','System.Drawing.Bitmap','DeviceIndependentBitmap','FileDrop','FileName','FileNameW');"
            "$unsupported = @($fmts | Where-Object { $allowed -notcontains $_ });"
            "$empty = ($fmts.Count -eq 0);"
            "$text = if ([System.Windows.Forms.Clipboard]::ContainsText()) { [System.Windows.Forms.Clipboard]::GetText() } else { $null };"
            "$html = if ([System.Windows.Forms.Clipboard]::ContainsText([System.Windows.Forms.TextDataFormat]::Html)) { [System.Windows.Forms.Clipboard]::GetText([System.Windows.Forms.TextDataFormat]::Html) } else { $null };"
            "$files = @(); if ([System.Windows.Forms.Clipboard]::ContainsFileDropList()) { $files = @([System.Windows.Forms.Clipboard]::GetFileDropList()) };"
            "$pngB64 = $null;"
            "if ([System.Windows.Forms.Clipboard]::ContainsData('PNG')) {"
            "  $s = [System.Windows.Forms.Clipboard]::GetData('PNG');"
            "  if ($s -is [System.IO.MemoryStream]) { $pngB64 = [Convert]::ToBase64String($s.ToArray()) }"
            "};"
            "if ($null -eq $pngB64 -and [System.Windows.Forms.Clipboard]::ContainsImage()) {"
            "  $img = [System.Windows.Forms.Clipboard]::GetImage();"
            "  if ($null -ne $img) {"
            "    $ms = New-Object System.IO.MemoryStream;"
            "    $img.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png);"
            "    $pngB64 = [Convert]::ToBase64String($ms.ToArray());"
            "    $ms.Dispose(); $img.Dispose();"
            "  }"
            "};"
            "@{ empty = $empty; text = $text; html = $html; png_b64 = $pngB64; files = $files; unsupported_formats = $unsupported } | ConvertTo-Json -Compress"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-STA", "-Command", ps],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10.0,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout.strip())
    except Exception:
        return None
    return None


def _restore_local_os_clipboard(snap: dict[str, Any] | None) -> bool:
    """Restore all saved native OS clipboard formats on local hosts via stdin."""
    if not snap:
        return False
    system = platform.system()
    try:
        if snap.get("empty"):
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-STA", "-Command", "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Clipboard]::Clear()"],
                capture_output=True,
                timeout=5.0,
            )
            return proc.returncode == 0
        ps = (
            "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8;"
            "[Console]::InputEncoding = [System.Text.Encoding]::UTF8;"
            "Add-Type -AssemblyName System.Windows.Forms;"
            "Add-Type -AssemblyName System.Drawing;"
            "$snap = [Console]::In.ReadToEnd() | ConvertFrom-Json;"
            "$obj = New-Object System.Windows.Forms.DataObject;"
            "$hasAny = $false;"
            "if ($null -ne $snap.files -and $snap.files.Count -gt 0) {"
            "  $sc = New-Object System.Collections.Specialized.StringCollection;"
            "  foreach ($f in $snap.files) { [void]$sc.Add([string]$f) };"
            "  $obj.SetFileDropList($sc); $hasAny = $true;"
            "};"
            "if ($null -ne $snap.png_b64) {"
            "  $bytes = [Convert]::FromBase64String([string]$snap.png_b64);"
            "  $msRaw = New-Object System.IO.MemoryStream(,$bytes);"
            "  $obj.SetData('PNG', $msRaw);"
            "  $msImg = New-Object System.IO.MemoryStream(,$bytes);"
            "  $img = [System.Drawing.Image]::FromStream($msImg);"
            "  $obj.SetImage($img); $hasAny = $true;"
            "};"
            "if ($null -ne $snap.html) { $obj.SetData([System.Windows.Forms.DataFormats]::Html, [string]$snap.html); $hasAny = $true };"
            "if ($null -ne $snap.text) { $obj.SetData([System.Windows.Forms.DataFormats]::UnicodeText, [string]$snap.text); $hasAny = $true };"
            "if ($hasAny) { [System.Windows.Forms.Clipboard]::SetDataObject($obj, $true) } else { exit 1 }"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-STA", "-Command", ps],
            input=json.dumps(snap),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10.0,
        )
        return proc.returncode == 0
    except Exception:
        return False


def run_clipboard_smoke(cdp: CDPClient, session_id: str, url: str) -> CheckResult:
    """Exercise /api/clipboard roundtrip and live viewer paste-sync preservation on local hosts."""
    local_host = is_loopback_url(url)
    local_snap = _read_local_os_clipboard() if local_host else None
    if not local_host or local_snap is None:
        return CheckResult(
            "7. Clipboard",
            True,
            "local host required for lossless clipboard check",
            skipped=True,
            status_label="SKIP",
        )
    unsupported = local_snap.get("unsupported_formats") or []
    if unsupported:
        return CheckResult(
            "7. Clipboard",
            True,
            f"unsupported host clipboard formats ({', '.join(unsupported[:3])})",
            skipped=True,
            status_label="SKIP",
        )

    nonce = os.urandom(4).hex()
    text_marker = f"tailremote-smoke-text-{nonce}"
    html_text = f"tailremote-smoke-html-{nonce}"
    html_marker = f"<b>{html_text}</b>"
    preserve_marker = f"tailremote-smoke-preserve-{nonce}"
    stale_local = f"tailremote-smoke-stale-local-{nonce}"
    fresh_local = f"tailremote-smoke-fresh-local-{nonce}"
    png_filename = f"smoke-clip-{nonce}.png"
    transfer_id = f"tr-smoke-{nonce}"
    expected_png = base64.b64decode(_SMOKE_PNG_B64)
    uploaded_local_paths: list[Path] = []

    try:
        # 6a. Plain text roundtrip
        text_res = cdp.evaluate(
            f"""(async () => {{
              const p = await fetch('/api/clipboard', {{
                method: 'POST', cache: 'no-store',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ text: {json.dumps(text_marker)} }}),
              }});
              const g = await fetch('/api/clipboard', {{ cache: 'no-store' }});
              const d = await g.json().catch(() => ({{}}));
              return {{ ok: p.ok && g.ok && d?.text === {json.dumps(text_marker)} }};
            }})()""",
            session_id,
        ) or {}
        text_ok = bool(text_res.get("ok"))

        # 6b. Rich HTML roundtrip with native clipboard markup verification
        html_res = cdp.evaluate(
            f"""(async () => {{
              const p = await fetch('/api/clipboard', {{
                method: 'POST', cache: 'no-store',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ html: {json.dumps(html_marker)}, text: {json.dumps(html_text)} }}),
              }});
              const g = await fetch('/api/clipboard', {{ cache: 'no-store' }});
              const d = await g.json().catch(() => ({{}}));
              return {{ postOk: p.ok, getOk: g.ok, text: typeof d?.text === 'string' ? d.text : '' }};
            }})()""",
            session_id,
        ) or {}
        cb_html = _read_local_os_clipboard()
        got_html_text = str(html_res.get("text") or "")
        http_text_ok = got_html_text == html_text
        html_ok = (
            bool(html_res.get("postOk"))
            and bool(html_res.get("getOk"))
            and http_text_ok
            and cb_html is not None
            and (html_marker in (cb_html.get("html") or ""))
        )

        # 6c. PNG upload and clipboard commit with native byte verification
        png_res = cdp.evaluate(
            f"""(async () => {{
              const pngBytes = Uint8Array.from(atob({json.dumps(_SMOKE_PNG_B64)}), c => c.charCodeAt(0));
              const transferId = {json.dumps(transfer_id)};
              const filename = {json.dumps(png_filename)};
              const up = await fetch('/api/files/upload', {{
                method: 'POST', cache: 'no-store',
                headers: {{
                  'X-Filename': encodeURIComponent(filename),
                  'X-Destination': 'clipboard',
                  'X-Transfer-Id': transferId,
                }},
                body: pngBytes,
              }});
              const upData = await up.json().catch(() => ({{}}));
              const uploadedPath = upData?.path || `${{transferId}}/${{upData?.name || filename}}`;
              const commit = up.ok ? await fetch('/api/clipboard', {{
                method: 'POST', cache: 'no-store',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ files: [uploadedPath] }}),
              }}) : {{ ok: false }};
              const g = await fetch('/api/clipboard', {{ cache: 'no-store' }});
              const d = await g.json().catch(() => ({{}}));
              return {{
                ok: up.ok && commit.ok && g.ok && d?.text !== {json.dumps(html_text)},
                uploadedPath,
              }};
            }})()""",
            session_id,
        ) or {}
        up_path_str = png_res.get("uploadedPath")
        if isinstance(up_path_str, str) and up_path_str:
            p_cand = Path(up_path_str)
            if p_cand.is_absolute():
                uploaded_local_paths.append(p_cand)
        cb_png = _read_local_os_clipboard()
        direct_match = cb_png is not None and cb_png.get("png_b64") == _SMOKE_PNG_B64
        file_match = False
        if cb_png is not None:
            for fpath in cb_png.get("files") or []:
                p = Path(fpath)
                if p.name == png_filename:
                    uploaded_local_paths.append(p)
                try:
                    if p.is_file() and p.read_bytes() == expected_png:
                        file_match = True
                except OSError:
                    pass
        png_ok = bool(png_res.get("ok")) and direct_match and file_match

        # 6d. Remote-internal preservation via live viewer paste/focus sync path
        preserve_res = cdp.evaluate(
            f"""(async () => {{
              const postCb = (body) => fetch('/api/clipboard', {{
                method: 'POST', cache: 'no-store',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify(body),
              }});
              const getCbText = async () => {{
                const r = await fetch('/api/clipboard', {{ cache: 'no-store' }});
                const d = await r.json().catch(() => ({{}}));
                return r.ok ? d?.text : null;
              }};

              const stage = document.getElementById('stage') || document.body;
              const origCbDesc = Object.getOwnPropertyDescriptor(navigator, 'clipboard');
              const origDcSend = RTCDataChannel.prototype.send;
              const cb = navigator.clipboard;
              const origRead = cb?.read ? cb.read.bind(cb) : null;
              const origReadText = cb?.readText ? cb.readText.bind(cb) : null;
              const origWriteText = cb?.writeText ? cb.writeText.bind(cb) : null;
              let mockLocal = {json.dumps(stale_local)};

              const restoreStub = () => {{
                try {{
                  RTCDataChannel.prototype.send = origDcSend;
                  if (cb) {{
                    Object.defineProperty(cb, 'read', {{ configurable: true, value: origRead || undefined }});
                    Object.defineProperty(cb, 'readText', {{ configurable: true, value: origReadText || undefined }});
                  }} else if (origCbDesc) {{
                    Object.defineProperty(navigator, 'clipboard', origCbDesc);
                  }} else {{
                    delete navigator.clipboard;
                  }}
                }} catch (_) {{}}
              }};

              try {{
                RTCDataChannel.prototype.send = function(data) {{
                  if (data instanceof ArrayBuffer && data.byteLength > 0) {{
                    const op = new Uint8Array(data, 0, 1)[0];
                    if (op === 0x05 || op === 0x06) return;
                  }} else if (ArrayBuffer.isView(data) && data.byteLength > 0) {{
                    const op = new Uint8Array(data.buffer, data.byteOffset, 1)[0];
                    if (op === 0x05 || op === 0x06) return;
                  }} else if (typeof data === 'string' && data.includes('"type":"key"')) {{
                    return;
                  }}
                  return origDcSend.call(this, data);
                }};
                if (cb) {{
                  Object.defineProperty(cb, 'read', {{ configurable: true, value: async () => [] }});
                  Object.defineProperty(cb, 'readText', {{ configurable: true, value: async () => mockLocal }});
                }} else {{
                  Object.defineProperty(navigator, 'clipboard', {{
                    configurable: true,
                    value: {{
                      read: async () => [],
                      readText: async () => mockLocal,
                      writeText: origWriteText || (async (v) => {{ mockLocal = v; }}),
                    }},
                  }});
                }}
                const setRemote = await postCb({{ text: {json.dumps(preserve_marker)} }});
                if (!setRemote.ok) return {{ ok: false, reason: 'set-remote-failed' }};

                stage.focus?.({{ preventScroll: true }});
                stage.dispatchEvent(new KeyboardEvent('keydown', {{ code: 'KeyC', key: 'c', ctrlKey: true, bubbles: true, cancelable: true }}));
                stage.dispatchEvent(new KeyboardEvent('keyup', {{ code: 'KeyC', key: 'c', ctrlKey: true, bubbles: true, cancelable: true }}));
                await new Promise(r => setTimeout(r, 120));

                window.dispatchEvent(new Event('blur'));
                window.dispatchEvent(new Event('focus'));
                stage.dispatchEvent(new KeyboardEvent('keydown', {{ code: 'KeyV', key: 'v', ctrlKey: true, bubbles: true, cancelable: true }}));
                stage.dispatchEvent(new KeyboardEvent('keyup', {{ code: 'KeyV', key: 'v', ctrlKey: true, bubbles: true, cancelable: true }}));
                await new Promise(r => setTimeout(r, 300));
                const afterStalePaste = await getCbText();

                const waitForCb = async (expected, timeoutMs = 2000) => {{
                  const deadline = Date.now() + timeoutMs;
                  let last = null;
                  while (Date.now() < deadline) {{
                    last = await getCbText();
                    if (last === expected) return last;
                    await new Promise(r => setTimeout(r, 50));
                  }}
                  return last;
                }};

                mockLocal = {json.dumps(fresh_local)};
                window.dispatchEvent(new Event('blur'));
                window.dispatchEvent(new Event('focus'));
                stage.dispatchEvent(new KeyboardEvent('keydown', {{ code: 'KeyV', key: 'v', ctrlKey: true, bubbles: true, cancelable: true }}));
                stage.dispatchEvent(new KeyboardEvent('keyup', {{ code: 'KeyV', key: 'v', ctrlKey: true, bubbles: true, cancelable: true }}));
                const afterFreshPaste = await waitForCb({json.dumps(fresh_local)}, 2000);

                return {{
                  ok: afterStalePaste === {json.dumps(preserve_marker)} && afterFreshPaste === {json.dumps(fresh_local)},
                  preserved: afterStalePaste === {json.dumps(preserve_marker)},
                  syncedFresh: afterFreshPaste === {json.dumps(fresh_local)},
                }};
              }} finally {{
                restoreStub();
              }}
            }})()""",
            session_id,
            user_gesture=True,
            timeout=20.0,
        ) or {}
        preserve_ok = bool(preserve_res.get("ok"))

        c6_ok = text_ok and html_ok and png_ok and preserve_ok
        c6_detail = (
            f"text={'ok' if text_ok else 'fail'}, "
            f"html={'ok' if html_ok else 'fail'}, "
            f"png={'ok' if png_ok else 'fail'}, "
            f"preserve={'ok' if preserve_ok else 'fail'}"
        )
        check_result = CheckResult("7. Clipboard", c6_ok, c6_detail)
    finally:
        restore_ok = _restore_local_os_clipboard(local_snap)
        if not restore_ok:
            print("WARNING: Failed to restore host clipboard after Check 6", file=sys.stderr)

        cleanup_dirs = [Path(tempfile.gettempdir()) / "TailRemoteClipboard" / transfer_id]
        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            cleanup_dirs.append(Path(local_appdata) / "Temp" / "TailRemoteClipboard" / transfer_id)
        if hasattr(os, "getuid"):
            cleanup_dirs.append(Path(f"/tmp/tailremote-clipboard-{os.getuid()}") / transfer_id)
        for p in uploaded_local_paths:
            try:
                p.unlink(missing_ok=True)
                if p.parent.name == transfer_id:
                    cleanup_dirs.append(p.parent)
            except OSError:
                pass
        for d in cleanup_dirs:
            try:
                if d.is_dir():
                    shutil.rmtree(d, ignore_errors=True)
            except OSError:
                pass
    if not restore_ok:
        check_result.passed = False
        check_result.detail += ", restore=fail"
    return check_result
