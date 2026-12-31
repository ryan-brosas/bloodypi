#!/usr/bin/env python3
"""PTY and CLI/RPC verification suite for ./bloodypi (stdlib only)."""

from __future__ import annotations

import argparse
import codecs
import dataclasses
import fcntl
import http.server
import json
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
from typing import Any, Callable, Optional, Union


@dataclasses.dataclass
class Cell:
    ch: str = " "
    fg: Optional[str] = None
    bg: Optional[str] = None
    attrs: int = 0


class TerminalEmulator:
    """Minimal VT/ANSI terminal emulator with ECH (CSI X) and SGR tracking."""

    def __init__(self, rows: int = 36, cols: int = 100) -> None:
        self.rows = rows
        self.cols = cols
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(cols)] for _ in range(rows)
        ]
        self.r = 0
        self.c = 0
        self.saved_pos: tuple[int, int] = (0, 0)
        self.scroll_top = 0
        self.scroll_end = rows
        self.fg: Optional[str] = None
        self.bg: Optional[str] = None
        self.attrs: int = 0
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self._state = "GROUND"
        self._buf = ""
        self._last_ch = " "
        self.raw_chunks: list[bytes] = []

    def _blank(self) -> Cell:
        return Cell(" ", self.fg, self.bg, 0)

    def _clamp_cursor(self) -> None:
        self.r = max(0, min(self.rows - 1, self.r))
        self.c = max(0, min(self.cols - 1, self.c))

    def _scroll_up(self, n: int = 1) -> None:
        top, end = self.scroll_top, self.scroll_end
        n = max(1, min(end - top, n))
        self.grid[top:end] = self.grid[top + n:end] + [
            [self._blank() for _ in range(self.cols)] for _ in range(n)
        ]

    def _scroll_down(self, n: int = 1) -> None:
        top, end = self.scroll_top, self.scroll_end
        n = max(1, min(end - top, n))
        self.grid[top:end] = [
            [self._blank() for _ in range(self.cols)] for _ in range(n)
        ] + self.grid[top:end - n]

    def _line_feed(self) -> None:
        if self.r == self.scroll_end - 1:
            self._scroll_up()
        else:
            self.r = min(self.rows - 1, self.r + 1)

    def feed(self, data: bytes) -> None:
        if not data:
            return
        self.raw_chunks.append(data)
        text = self._decoder.decode(data, final=False)
        for ch in text:
            self._process_char(ch)

    def _process_char(self, ch: str) -> None:
        st = self._state
        if st == "GROUND":
            if ch == "\x1b":
                self._state = "ESC"
            elif ch == "\r":
                self.c = 0
            elif ch == "\n":
                self._line_feed()
            elif ch == "\b":
                if self.c > 0:
                    self.c -= 1
            elif ch == "\t":
                self.c = min(self.cols - 1, ((self.c // 8) + 1) * 8)
            elif ord(ch) < 32 or ord(ch) == 127:
                pass
            else:
                if self.c >= self.cols:
                    self.c = 0
                    self._line_feed()
                self.grid[self.r][self.c] = Cell(ch, self.fg, self.bg, self.attrs)
                self._last_ch = ch
                self.c += 1
        elif st == "ESC":
            if ch == "[":
                self._state = "CSI"
                self._buf = ""
            elif ch == "]":
                self._state = "OSC"
                self._buf = ""
            elif ch in ("P", "_", "^", "X"):
                self._state = "DCS"
                self._buf = ""
            elif ch == "7":
                self.saved_pos = (self.r, self.c)
                self._state = "GROUND"
            elif ch == "8":
                self.r, self.c = self.saved_pos
                self._clamp_cursor()
                self._state = "GROUND"
            elif ch == "M":
                if self.r == self.scroll_top:
                    self._scroll_down()
                else:
                    self.r = max(0, self.r - 1)
                self._state = "GROUND"
            elif ch in ("(", ")", "*", "+"):
                self._state = "CHARSET"
            else:
                self._state = "GROUND"
        elif st == "CHARSET":
            self._state = "GROUND"
        elif st == "OSC":
            if ch == "\x07":
                self._state = "GROUND"
            elif ch == "\x1b":
                self._state = "OSC_ESC"
        elif st == "OSC_ESC":
            if ch == "\\":
                self._state = "GROUND"
            else:
                self._state = "OSC"
        elif st == "DCS":
            if ch == "\x1b":
                self._state = "DCS_ESC"
        elif st == "DCS_ESC":
            if ch == "\\":
                self._state = "GROUND"
            else:
                self._state = "DCS"
        elif st == "CSI":
            if "@" <= ch <= "~":
                self._dispatch_csi(self._buf, ch)
                self._state = "GROUND"
            else:
                self._buf += ch

    def _parse_params(self, raw: str, default: int = 1) -> list[int]:
        clean = raw.lstrip("?>=!")
        if not clean:
            return [default]
        out: list[int] = []
        for part in clean.split(";"):
            if part == "":
                out.append(default)
            else:
                try:
                    out.append(int(part))
                except ValueError:
                    out.append(default)
        return out

    def _dispatch_csi(self, raw: str, final: str) -> None:
        is_priv = raw.startswith(("?", ">", "=", "!"))
        if final in ("H", "f"):
            params = self._parse_params(raw, 1)
            row = params[0] if len(params) >= 1 else 1
            col = params[1] if len(params) >= 2 else 1
            self.r = max(0, min(self.rows - 1, row - 1))
            self.c = max(0, min(self.cols - 1, col - 1))
        elif final == "A":
            n = self._parse_params(raw, 1)[0]
            self.r = max(0, self.r - max(1, n))
        elif final == "B":
            n = self._parse_params(raw, 1)[0]
            self.r = min(self.rows - 1, self.r + max(1, n))
        elif final == "C":
            n = self._parse_params(raw, 1)[0]
            self.c = min(self.cols - 1, self.c + max(1, n))
        elif final == "D":
            n = self._parse_params(raw, 1)[0]
            self.c = max(0, self.c - max(1, n))
        elif final == "G":
            col = self._parse_params(raw, 1)[0]
            self.c = max(0, min(self.cols - 1, col - 1))
        elif final == "d":
            row = self._parse_params(raw, 1)[0]
            self.r = max(0, min(self.rows - 1, row - 1))
        elif final == "J":
            mode = self._parse_params(raw, 0)[0]
            if mode in (2, 3):
                for rr in range(self.rows):
                    for cc in range(self.cols):
                        self.grid[rr][cc] = self._blank()
            elif mode == 0:
                for cc in range(self.c, self.cols):
                    self.grid[self.r][cc] = self._blank()
                for rr in range(self.r + 1, self.rows):
                    for cc in range(self.cols):
                        self.grid[rr][cc] = self._blank()
            elif mode == 1:
                for rr in range(0, self.r):
                    for cc in range(self.cols):
                        self.grid[rr][cc] = self._blank()
                for cc in range(0, min(self.cols, self.c + 1)):
                    self.grid[self.r][cc] = self._blank()
        elif final == "K":
            mode = self._parse_params(raw, 0)[0]
            if mode == 0:
                for cc in range(self.c, self.cols):
                    self.grid[self.r][cc] = self._blank()
            elif mode == 1:
                for cc in range(0, min(self.cols, self.c + 1)):
                    self.grid[self.r][cc] = self._blank()
            elif mode == 2:
                for cc in range(self.cols):
                    self.grid[self.r][cc] = self._blank()
        elif final == "X":
            # ECH: Erase Characters from cursor without moving cursor
            n = max(1, self._parse_params(raw, 1)[0])
            for cc in range(self.c, min(self.cols, self.c + n)):
                self.grid[self.r][cc] = self._blank()
        elif final == "r" and not is_priv:
            # DECSTBM limits the renderer’s scroll to a band, leaving the footer in place.
            params = self._parse_params(raw, 0)
            top = (params[0] or 1) - 1
            end = (params[1] if len(params) > 1 else 0) or self.rows
            if 0 <= top < end - 1 < self.rows:
                self.scroll_top, self.scroll_end = top, end
                self.r = self.c = 0
        elif final == "S":
            n = max(1, self._parse_params(raw, 1)[0])
            self._scroll_up(n)
        elif final == "T":
            n = max(1, self._parse_params(raw, 1)[0])
            self._scroll_down(n)
        elif final == "b" and not is_priv:
            # REP: Repeat preceding graphic character n times
            n = max(1, self._parse_params(raw, 1)[0])
            for _ in range(n):
                if self.c >= self.cols:
                    self.c = 0
                    self._line_feed()
                self.grid[self.r][self.c] = Cell(self._last_ch, self.fg, self.bg, self.attrs)
                self.c += 1
        elif final == "s" and not is_priv:
            self.saved_pos = (self.r, self.c)
        elif final == "u" and not is_priv:
            self.r, self.c = self.saved_pos
            self._clamp_cursor()
        elif final == "m" and not is_priv:
            self._apply_sgr(raw)

    def _apply_sgr(self, raw: str) -> None:
        if not raw:
            params = [0]
        else:
            params = []
            for part in raw.split(";"):
                try:
                    params.append(int(part) if part else 0)
                except ValueError:
                    params.append(0)
        i = 0
        while i < len(params):
            p = params[i]
            if p == 0:
                self.fg = None
                self.bg = None
                self.attrs = 0
            elif p in (1, 2, 3, 4, 7):
                self.attrs |= 1 << p
            elif p == 22:
                self.attrs &= ~((1 << 1) | (1 << 2))
            elif p == 23:
                self.attrs &= ~(1 << 3)
            elif p == 24:
                self.attrs &= ~(1 << 4)
            elif p == 27:
                self.attrs &= ~(1 << 7)
            elif 30 <= p <= 37 or 90 <= p <= 97:
                self.fg = f"c{p}"
            elif p == 39:
                self.fg = None
            elif 40 <= p <= 47 or 100 <= p <= 107:
                self.bg = f"c{p}"
            elif p == 49:
                self.bg = None
            elif p in (38, 48) and i + 1 < len(params):
                mode = params[i + 1]
                if mode == 2 and i + 4 < len(params):
                    r, g, b = params[i + 2], params[i + 3], params[i + 4]
                    val = f"rgb({r},{g},{b})"
                    if p == 38:
                        self.fg = val
                    else:
                        self.bg = val
                    i += 4
                elif mode == 5 and i + 2 < len(params):
                    val = f"256:{params[i + 2]}"
                    if p == 38:
                        self.fg = val
                    else:
                        self.bg = val
                    i += 2
            i += 1

    def lines(self) -> list[str]:
        return ["".join(cell.ch for cell in row).rstrip() for row in self.grid]

    def text(self) -> str:
        return "\n".join(self.lines())

    def raw_text(self) -> str:
        return b"".join(self.raw_chunks).decode("utf-8", errors="replace")

    def row_fg_colors(self, row: int) -> set[str]:
        if not (0 <= row < self.rows):
            return set()
        return {c.fg for c in self.grid[row] if c.fg is not None and c.ch != " "}


from _verify_env import clean_base_env as _clean_base_env

_SYNTHETIC_AGENT_DIR: Optional[str] = None


def bloodypi_env() -> dict[str, str]:
    if _SYNTHETIC_AGENT_DIR:
        return {"BLOODYPI_AGENT_DIR": _SYNTHETIC_AGENT_DIR}
    return {}


class PtySession:
    """Spawn a command in a real PTY and interact with it via TerminalEmulator."""

    def __init__(
        self,
        argv: list[str],
        rows: int = 36,
        cols: int = 100,
        cwd: Optional[str] = None,
        env_extra: Optional[dict[str, str]] = None,
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.term = TerminalEmulator(rows, cols)
        self.master_fd: Optional[int] = None
        self.pid: Optional[int] = None
        self.start_ts = time.monotonic()
        self.first_byte_ts: Optional[float] = None

        pid, fd = pty.fork()
        if pid == 0:
            if cwd:
                os.chdir(cwd)
            env = _clean_base_env() if env_extra is not None else os.environ.copy()
            env["TERM"] = "xterm-256color"
            env["COLORTERM"] = "truecolor"
            env.pop("NO_COLOR", None)
            if env_extra:
                env.update(env_extra)
            fcntl.ioctl(
                0,
                termios.TIOCSWINSZ,
                struct.pack("HHHH", rows, cols, 0, 0),
            )
            os.execvpe(argv[0], argv, env)
        else:
            self.pid = pid
            self.master_fd = fd
            fcntl.ioctl(
                fd,
                termios.TIOCSWINSZ,
                struct.pack("HHHH", rows, cols, 0, 0),
            )
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            fcntl.fcntl(fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)

    def read_until(
        self,
        predicate: Optional[Callable[[TerminalEmulator], bool]] = None,
        timeout: float = 4.0,
        idle_grace: float = 0.2,
    ) -> bool:
        assert self.master_fd is not None
        deadline = time.monotonic() + timeout
        last_rx = time.monotonic()
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            wait_s = min(0.05, max(0.005, remaining))
            rlist, _, _ = select.select([self.master_fd], [], [], wait_s)
            if rlist:
                try:
                    chunk = os.read(self.master_fd, 65536)
                except OSError:
                    chunk = b""
                if chunk:
                    if self.first_byte_ts is None:
                        self.first_byte_ts = time.monotonic()
                    self.term.feed(chunk)
                    last_rx = time.monotonic()
                    if predicate and predicate(self.term):
                        return True
                else:
                    break
            else:
                if predicate is None and self.first_byte_ts is not None:
                    if time.monotonic() - last_rx >= idle_grace:
                        return True
                if predicate and predicate(self.term):
                    return True
        return predicate(self.term) if predicate else (self.first_byte_ts is not None)

    def drain(self, duration: float = 0.25) -> None:
        self.read_until(predicate=None, timeout=duration, idle_grace=duration)

    def send(self, data: bytes) -> None:
        assert self.master_fd is not None
        os.write(self.master_fd, data)

    def send_text(self, text: str) -> None:
        self.send(text.encode("utf-8"))

    def send_sgr_mouse(self, btn: int, col: int, row: int, release: bool = False) -> None:
        suffix = "m" if release else "M"
        self.send(f"\x1b[<{btn};{col};{row}{suffix}".encode("ascii"))

    def first_byte_ms(self) -> Optional[float]:
        if self.first_byte_ts is None:
            return None
        return (self.first_byte_ts - self.start_ts) * 1000.0

    def close(self) -> None:
        if self.master_fd is not None:
            try:
                os.close(self.master_fd)
            except OSError:
                pass
            self.master_fd = None
        if self.pid is not None:
            try:
                os.kill(self.pid, signal.SIGTERM)
            except OSError:
                pass
            for _ in range(10):
                try:
                    wpid, _ = os.waitpid(self.pid, os.WNOHANG)
                    if wpid != 0:
                        self.pid = None
                        return
                except ChildProcessError:
                    self.pid = None
                    return
                time.sleep(0.02)
            try:
                os.kill(self.pid, signal.SIGKILL)
                os.waitpid(self.pid, 0)
            except (OSError, ChildProcessError):
                pass
            self.pid = None


def find_editor_borders(lines: list[str]) -> list[int]:
    """Return row indices that are full-width horizontal border lines (────)."""
    return [i for i, ln in enumerate(lines) if ln.count("─") >= 40]


def wait_for_ready(sess: PtySession, timeout: float = 5.0) -> bool:
    return sess.read_until(
        lambda t: len(find_editor_borders(t.lines())) >= 2,
        timeout=timeout,
    )


def check_startup(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    sess = PtySession(
        [bin_path, "--no-session"],
        rows=36,
        cols=100,
        cwd=repo_root,
        env_extra=bloodypi_env(),
    )
    try:
        ready = wait_for_ready(sess)
        sess.drain(0.25)
        lines = sess.term.lines()
        borders = find_editor_borders(lines)
        first_ms = sess.first_byte_ms()

        errors: list[str] = []
        if not ready:
            errors.append("TUI did not render editor borders within timeout")
        if lines and ("bloodypi" in lines[0].lower() and "────" not in lines[0]):
            errors.append(f"unexpected top bar on row 0: {lines[0]!r}")
        screen_text = "\n".join(lines)
        if "bloodypi" not in screen_text.lower():
            errors.append("startup banner missing 'bloodypi'")
        if re.search(r"\bpi v", screen_text.lower()):
            errors.append("startup banner still contains 'pi v'")
        if len(borders) < 2:
            errors.append(f"expected >=2 full-width editor borders, found {borders}")
        else:
            top_b, bot_b = borders[-2], borders[-1]
            for r in range(top_b, bot_b + 1):
                if "│" in lines[r]:
                    errors.append(f"unexpected '│' side bar on editor row {r}: {lines[r]!r}")
            footer_lines = [ln for ln in lines[bot_b + 1 :] if ln.strip()]
            if len(footer_lines) < 2:
                errors.append(f"expected 2-line footer, got {footer_lines!r}")
            else:
                f1, f2 = footer_lines[0], footer_lines[1]
                if "~/" not in f1 and "(" not in f1:
                    errors.append(f"footer line 1 missing path/branch: {f1!r}")
                if ("↑" not in f2 and "↓" not in f2) or "•" not in f2:
                    errors.append(f"footer line 2 missing tokens/model•thinking: {f2!r}")
                if "deep-research-max-preview" in f2:
                    errors.append(f"default model is stale deep-research-max-preview: {f2!r}")

        details: dict = {
            "first_byte_ms": round(first_ms, 1) if first_ms is not None else None,
            "border_rows": borders,
        }

        pi_bin = shutil.which("pi")
        if pi_bin:
            pi_sess = PtySession([pi_bin, "--no-session"], rows=36, cols=100, cwd=repo_root)
            try:
                pi_ready = wait_for_ready(pi_sess, timeout=5.0)
                details["pi_compare"] = {
                    "pi_path": pi_bin,
                    "pi_ready": pi_ready,
                    "pi_first_byte_ms": round(pi_sess.first_byte_ms(), 1)
                    if pi_sess.first_byte_ms() is not None
                    else None,
                }
            finally:
                pi_sess.close()

        ok = len(errors) == 0
        msg = (
            f"first_byte={details['first_byte_ms']}ms"
            if ok
            else "; ".join(errors)
        )
        return ok, msg, details
    finally:
        sess.close()


def check_editor_shortcuts(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    sess = PtySession(
        [bin_path, "--no-session"],
        rows=36,
        cols=100,
        cwd=repo_root,
        env_extra=bloodypi_env(),
    )
    try:
        if not wait_for_ready(sess):
            return False, "TUI failed to start", {}
        sess.drain(0.2)
        errors: list[str] = []

        # 1. Typing
        sess.send_text("hello world")
        if not sess.read_until(lambda t: "hello world" in t.text(), timeout=2.0):
            errors.append("typing 'hello world' not visible")

        # 2. Shift+Tab thinking level & border RGB color change
        borders_before = find_editor_borders(sess.term.lines())
        top_row = borders_before[-2] if len(borders_before) >= 2 else 0
        fg_before = sess.term.row_fg_colors(top_row)
        footer_before = "\n".join(sess.term.lines()[-3:])

        sess.send(b"\x1b[Z")  # Shift+Tab
        sess.drain(0.25)
        borders_after = find_editor_borders(sess.term.lines())
        top_row_after = borders_after[-2] if len(borders_after) >= 2 else top_row
        fg_after = sess.term.row_fg_colors(top_row_after)
        footer_after = "\n".join(sess.term.lines()[-3:])
        if footer_before == footer_after:
            errors.append("Shift+Tab did not change thinking level in footer")
        if fg_before == fg_after:
            errors.append(f"Shift+Tab did not change border RGB color ({fg_before} == {fg_after})")

        # 3. Ctrl+K / Ctrl+Y kill-ring roundtrip
        sess.send(b"\x01")  # Ctrl+A (start of line)
        sess.drain(0.1)
        sess.send(b"\x0b")  # Ctrl+K (kill to end of line)
        if not sess.read_until(lambda t: "hello world" not in t.text(), timeout=1.5):
            errors.append("Ctrl+K did not clear 'hello world'")
        sess.send(b"\x19")  # Ctrl+Y (yank)
        if not sess.read_until(lambda t: "hello world" in t.text(), timeout=1.5):
            errors.append("Ctrl+Y did not restore 'hello world'")

        # 4. Ctrl+_ (0x1f) undo
        sess.send(b"\x1f")
        if not sess.read_until(lambda t: "hello world" not in t.text(), timeout=1.5):
            errors.append("Ctrl+_ (0x1f) undo did not revert yanked text")

        # Clear any remaining text
        sess.send(b"\x15")  # Ctrl+U
        sess.drain(0.15)

        # 5. '/' slash popup
        sess.send_text("/")
        if not sess.read_until(
            lambda t: "/help" in t.text() or "/settings" in t.text(), timeout=2.0
        ):
            errors.append("'/' did not open slash command popup")
        sess.send(b"\x15")  # Ctrl+U
        sess.drain(0.15)

        # 6. '@' file popup
        sess.send_text("@")
        if not sess.read_until(
            lambda t: "AGENTS.md" in t.text() or "docs" in t.text() or "blood" in t.text(),
            timeout=2.5,
        ):
            errors.append("'@' did not open file picker popup")

        ok = len(errors) == 0
        return ok, "all shortcuts verified" if ok else "; ".join(errors), {
            "fg_before": sorted(fg_before),
            "fg_after": sorted(fg_after),
        }
    finally:
        sess.close()


def check_configured_shortcuts(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    def editor(term: TerminalEmulator) -> str:
        lines = term.lines()
        borders = find_editor_borders(lines)
        return "\n".join(lines[borders[-2] + 1 : borders[-1]]).strip() if len(borders) >= 2 else ""

    def model(term: TerminalEmulator) -> str:
        match = re.search(r"(\S+/\S+) •", term.lines()[-1])
        return match.group(1) if match else ""

    with tempfile.TemporaryDirectory(prefix="bloodypi-pty-keys-") as agent_dir:
        with open(os.path.join(agent_dir, "auth.json"), "w", encoding="utf-8") as fh:
            json.dump({"anthropic": {"type": "api_key", "key": "synthetic-verify-key"}}, fh)
        path = os.path.join(agent_dir, "keybindings.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"app.model.select": ["ctrl+e", "ctrl+l"], "app.model.cycleForward": []}, fh)

        sess = PtySession(
            [bin_path, "--offline", "--no-session"],
            cwd=repo_root,
            env_extra={"BLOODYPI_AGENT_DIR": agent_dir},
        )
        try:
            if not wait_for_ready(sess) or not sess.read_until(lambda t: bool(model(t))):
                return False, "TUI failed to show the model footer", {}
            errors: list[str] = []
            for name, key in (("Ctrl+E", b"\x05"), ("Ctrl+L", b"\x0c")):
                sess.send(key)
                if not sess.read_until(lambda t: "Select Model" in t.text(), timeout=2):
                    errors.append(f"{name} did not open the configured model picker")
                    continue
                sess.send(b"\x1b")
                if not sess.read_until(lambda t: "Select Model" not in t.text(), timeout=2):
                    return False, "Esc failed to close the model picker", {}

            # The typed draft confirms that the preceding unbound key was processed.
            before = model(sess.term)
            sess.send(b"\x10draft")
            if not sess.read_until(lambda t: editor(t) == "draft"):
                return False, "Could not enter a draft after Ctrl+P", {}
            sess.drain()
            if model(sess.term) != before:
                errors.append("Ctrl+P cycled models despite an empty cycleForward binding")

            # The lower editor rule and footer must survive a multiline paste and undo.
            sess.send(b"\x1b[200~\r\nsecond\tline\x1b[201~")
            if not sess.read_until(lambda t: editor(t).splitlines() == ["draft", " second    line"] and model(t) == before):
                return False, "Multiline paste damaged the editor or footer", {}
            sess.send(b"\x1f")
            if not sess.read_until(lambda t: editor(t) == "draft" and model(t) == before):
                return False, "Could not undo multiline paste", {}

            # /reload supplies a local history entry and restores the default Ctrl+P conflict.
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"tui.editor.historyPrevious": "ctrl+p", "tui.editor.historyNext": "ctrl+n"}, fh)
            sess.send(b"\x15/reload\r")
            if not sess.read_until(lambda t: "Reloaded keybindings" in t.text()):
                return False, "Could not reload keybindings", {}
            sess.send_text("unsent")
            if not sess.read_until(lambda t: editor(t) == "unsent"):
                return False, "Could not enter a draft after reload", {}
            before = model(sess.term)
            sess.send(b"\x10")
            if not sess.read_until(lambda t: editor(t) == "/reload", timeout=2):
                errors.append("Ctrl+P did not recall the previous prompt after reload")
            sess.send(b"\x0e")
            if not sess.read_until(lambda t: editor(t) == "unsent", timeout=2):
                errors.append("Ctrl+N did not restore the draft")
            if not before or model(sess.term) != before:
                errors.append("Model cycling took precedence over prompt history")
            return not errors, "; ".join(errors) or "alternate keys, unbinding and live history reload verified", {}
        finally:
            sess.close()


def check_bash_and_scroll(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    sess = PtySession(
        [bin_path, "--no-session"],
        rows=36,
        cols=100,
        cwd=repo_root,
        env_extra=bloodypi_env(),
    )
    try:
        if not wait_for_ready(sess):
            return False, "TUI failed to start", {}
        sess.drain(0.2)
        errors: list[str] = []

        sess.send_text("!seq 1 40\r")
        finished = sess.read_until(
            lambda t: "seq 1 40" in t.text() and "running" not in t.text() and "40" in t.text(),
            timeout=5.0,
        )
        sess.drain(0.25)
        txt = sess.term.text()
        if not finished:
            errors.append("bash card for '!seq 1 40' did not finish cleanly")
        if "⠋" in txt or "running" in txt:
            errors.append("bash card stuck in running/spinner state")

        # Count occurrences of "$ seq 1 40" to ensure ONE card
        card_headers = sum(1 for ln in sess.term.lines() if "seq 1 40" in ln)
        if card_headers != 1:
            errors.append(f"expected 1 bash card header, saw {card_headers}")

        # Ctrl+O expands to bottom (40 visible)
        sess.send(b"\x0f")
        if not sess.read_until(
            lambda t: any(re.search(r"^\s*(?:[│┃|]\s*)?40(?:\s|$)", ln) for ln in t.lines()),
            timeout=2.0,
        ):
            errors.append("Ctrl+O did not expand bash card to show line '40'")

        # SGR wheel up (btn=64) reaches line '1'
        reached_top = False
        for _ in range(30):
            sess.send_sgr_mouse(64, 10, 5, release=False)
            sess.drain(0.04)
            if any(re.search(r"^\s*(?:[│┃|]\s*)?1(?:\s|$)", ln) for ln in sess.term.lines()):
                reached_top = True
                break
        if not reached_top:
            errors.append("SGR wheel up did not reach line '1'")

        # PageDown scrolls down
        before_pd = sess.term.text()
        sess.send(b"\x1b[6~")
        sess.drain(0.2)
        after_pd = sess.term.text()
        if before_pd == after_pd:
            errors.append("PageDown did not scroll down")

        ok = len(errors) == 0
        return ok, "bash card + Ctrl+O + wheel + PageDown OK" if ok else "; ".join(errors), {}
    finally:
        sess.close()


def check_collapsed_cards_and_scrollbar_drag(
    bin_path: str, repo_root: str
) -> tuple[bool, str, dict]:
    sess = PtySession(
        [bin_path, "--no-session"],
        rows=30,
        cols=100,
        cwd=repo_root,
        env_extra=bloodypi_env(),
    )
    try:
        if not wait_for_ready(sess):
            return False, "TUI failed to start", {}
        sess.drain(0.2)
        errors: list[str] = []

        for tag in ("CARD_A", "CARD_B", "CARD_C", "CARD_D"):
            cmd = f'!printf "{tag}_%d\\n" $(seq 1 12)\r'
            sess.send_text(cmd)
            ok_card = sess.read_until(
                lambda t, tg=tag: f"{tg}_12" in t.text(),
                timeout=5.0,
            )
            if not ok_card:
                tail = " | ".join(ln.strip() for ln in sess.term.lines()[-8:] if ln.strip())
                errors.append(f"collapsed card {tag} did not finish (tail={tail!r})")
            sess.drain(0.3)

        borders = find_editor_borders(sess.term.lines())
        hist_h = borders[0] if borders else 22

        # SGR click top of scrollbar (col=cols, row=1) -> jumps to CARD_A
        sess.send_sgr_mouse(0, sess.cols, 1, release=False)
        sess.send_sgr_mouse(0, sess.cols, 1, release=True)
        if not sess.read_until(lambda t: "CARD_A" in t.text(), timeout=2.0):
            errors.append("scrollbar top click (col=cols, row=1) did not jump to CARD_A")

        # SGR drag to bottom (col=cols, row=hist_h) -> scrolls to CARD_D
        sess.send_sgr_mouse(0, sess.cols, 1, release=False)
        sess.drain(0.05)
        sess.send_sgr_mouse(32, sess.cols, max(2, hist_h // 2), release=False)
        sess.drain(0.05)
        sess.send_sgr_mouse(32, sess.cols, hist_h, release=False)
        sess.send_sgr_mouse(0, sess.cols, hist_h, release=True)
        if not sess.read_until(lambda t: "CARD_D" in t.text(), timeout=2.0):
            errors.append(f"scrollbar drag to row={hist_h} did not scroll to CARD_D")

        ok = len(errors) == 0
        return ok, "4 collapsed cards + scrollbar click/drag OK" if ok else "; ".join(errors), {
            "hist_h": hist_h
        }
    finally:
        sess.close()


def check_overlays_and_eggs(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    sess = PtySession(
        [bin_path, "--no-session"],
        rows=36,
        cols=100,
        cwd=repo_root,
        env_extra=bloodypi_env(),
    )
    try:
        if not wait_for_ready(sess):
            return False, "TUI failed to start", {}
        sess.drain(0.2)
        errors: list[str] = []

        # 1. Ctrl+L ModelPicker Down x20 scrolls past row 12, then filter 'codex'
        sess.send(b"\x0c")  # Ctrl+L
        if not sess.read_until(lambda t: "Filter models" in t.text() or "Select Model" in t.text(), timeout=2.0):
            errors.append("Ctrl+L did not open ModelPicker")
        else:
            before_down = sess.term.text()
            for _ in range(20):
                sess.send(b"\x1b[B")  # Down arrow
                time.sleep(0.015)
            sess.drain(0.2)
            if sess.term.text() == before_down:
                errors.append("Down x20 in ModelPicker did not scroll list")
            sess.send_text("codex")
            sess.drain(0.25)
            txt = sess.term.text()
            if "Filter models..." in txt:
                errors.append("stale 'Filter models...' placeholder remained after typing 'codex'")
            sess.send(b"\x1b")  # Esc
            sess.drain(0.2)

        def open_slash(cmd: str, marker: str) -> bool:
            sess.send_text(cmd + "\r")
            return sess.read_until(
                lambda t: marker.lower() in t.text().lower(), timeout=2.5
            )

        # 2. /settings
        if not open_slash("/settings", "settings"):
            errors.append("/settings overlay did not open")
        sess.send(b"\x1b")
        sess.drain(0.2)

        # 3. /theme (live preview + Esc revert)
        borders = find_editor_borders(sess.term.lines())
        fg_before = sess.term.row_fg_colors(borders[-2]) if len(borders) >= 2 else set()
        if not open_slash("/theme", "theme"):
            errors.append("/theme overlay did not open")
        else:
            sess.send(b"\x1b[B")  # Down to preview next theme
            sess.drain(0.2)
            sess.send(b"\x1b")  # Esc to revert
            sess.drain(0.2)
            borders_after = find_editor_borders(sess.term.lines())
            fg_after = sess.term.row_fg_colors(borders_after[-2]) if len(borders_after) >= 2 else set()
            if fg_before and fg_after and fg_before != fg_after:
                errors.append(f"/theme Esc did not revert border color ({fg_before} vs {fg_after})")

        # 4. /tree
        if not open_slash("/tree", "tree"):
            errors.append("/tree overlay did not open")
        sess.send(b"\x1b")
        sess.drain(0.2)

        # 5. /hotkeys
        if not open_slash("/hotkeys", "ctrl+"):
            errors.append("/hotkeys overlay did not open")
        sess.send(b"\x1b")
        sess.drain(0.2)

        # 6. /login
        if not open_slash("/login", "login"):
            errors.append("/login overlay did not open")
        sess.send(b"\x1b")
        sess.drain(0.2)

        # 7. /armin
        if not open_slash("/armin", "armin"):
            errors.append("/armin easter egg did not open")
        sess.send(b"\x1b")
        sess.drain(0.2)

        # 8. /3d
        sess.send_text("/3d \r")
        sess.drain(0.6)
        raw = sess.term.raw_text()
        screen = sess.term.text()
        if "38;2;" not in raw:
            errors.append("/3d output missing truecolor '38;2;' SGR sequences")
        if "[38;2;" in screen:
            errors.append("/3d rendered literal '[38;2;' on emulated screen")
        sess.send(b"\x1b")
        sess.drain(0.15)

        ok = len(errors) == 0
        return ok, "all overlays and easter eggs OK" if ok else "; ".join(errors), {}
    finally:
        sess.close()


def check_cli_rpc_export(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    errors: list[str] = []
    sub_env = {**_clean_base_env(), **bloodypi_env()}
    doctor_env = {**_clean_base_env(), "HOME": "/tmp"}

    def run_cli(
        args: list[str], timeout: float = 10.0, use_synthetic_env: bool = True
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [bin_path, *args],
            cwd=repo_root,
            env=sub_env if use_synthetic_env else doctor_env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    # --help, --version, --doctor
    for flag, needle in (
        (["--help"], "Usage:"),
        (["--version"], "bloodypi "),
        (["--doctor"], "bloodypi doctor"),
    ):
        res = run_cli(flag, use_synthetic_env=(flag != ["--doctor"]))
        if res.returncode != 0 or needle not in (res.stdout + res.stderr):
            errors.append(f"{flag} failed (rc={res.returncode})")
        elif flag == ["--doctor"] and ".bloodypi/agent" not in res.stdout:
            errors.append(f"--doctor missing .bloodypi/agent path: {res.stdout!r}")

    # --list-models --offline
    lm_all = run_cli(["--offline", "--list-models"])
    if lm_all.returncode != 0 or "provider" not in lm_all.stdout:
        errors.append(f"--list-models failed (rc={lm_all.returncode})")

    # --list-models codex --offline
    lm_codex = run_cli(["--offline", "--list-models", "codex"])
    if lm_codex.returncode != 0:
        errors.append(f"--list-models codex failed (rc={lm_codex.returncode})")
    else:
        for ln in lm_codex.stdout.splitlines():
            parts = ln.split()
            if len(parts) >= 2 and parts[0] == "openai-codex" and parts[1] == "gpt-5.3-codex":
                errors.append("stale gpt-5.3-codex found under openai-codex")
        if "openai-codex" not in lm_codex.stdout:
            errors.append("--list-models codex missing openai-codex models")

    # --mode rpc
    rpc_in = (
        '{"type":"get_state","id":"1"}\n'
        '{"type":"get_available_models","id":"2"}\n'
        '{"type":"get_commands","id":"3"}\n'
        '{"type":"get_available_thinking_levels","id":"4"}\n'
        '{"type":"get_entries","id":"5"}\n'
        '{"type":"get_tree","id":"6"}\n'
    )
    rpc_res = subprocess.run(
        [bin_path, "--mode", "rpc", "--no-session"],
        cwd=repo_root,
        env=sub_env,
        input=rpc_in,
        capture_output=True,
        text=True,
        timeout=10.0,
    )
    if rpc_res.returncode != 0:
        errors.append(f"--mode rpc failed (rc={rpc_res.returncode})")
    else:
        cmds_seen: set[str] = set()
        for ln in rpc_res.stdout.splitlines():
            ln = ln.strip()
            if not ln.startswith("{"):
                continue
            try:
                obj = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if obj.get("type") == "response" and obj.get("success") is True:
                cmds_seen.add(str(obj.get("command", "")))
        missing = {
            "get_state",
            "get_available_models",
            "get_commands",
            "get_available_thinking_levels",
            "get_entries",
            "get_tree",
        } - cmds_seen
        if missing:
            errors.append(f"--mode rpc missing responses for {sorted(missing)}")

    # --export on a temp .jsonl file
    with tempfile.TemporaryDirectory(prefix="bloodypi-export-") as td:
        jsonl_path = os.path.join(td, "session.jsonl")
        html_path = os.path.join(td, "session.html")
        with open(jsonl_path, "w", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "type": "session",
                        "version": 3,
                        "id": "test-session-1",
                        "timestamp": "2026-01-01T00:00:00Z",
                        "cwd": repo_root,
                    }
                )
                + "\n"
            )
            fh.write(
                json.dumps(
                    {
                        "type": "message",
                        "id": "msg-1",
                        "timestamp": "2026-01-01T00:00:01Z",
                        "message": {"role": "user", "content": "hello export"},
                    }
                )
                + "\n"
            )
        exp_res = run_cli(["--export", jsonl_path, html_path])
        if exp_res.returncode != 0 or not os.path.isfile(html_path) or os.path.getsize(html_path) == 0:
            errors.append(f"--export failed (rc={exp_res.returncode}, stderr={exp_res.stderr.strip()!r})")

    ok = len(errors) == 0
    return ok, "CLI, RPC, and --export OK" if ok else "; ".join(errors), {}


def _sse_tool_call(call_id: str, name: str, args: dict[str, Any]) -> bytes:
    args_json = json.dumps(args)
    events = [
        (
            "response.output_item.added",
            {"type": "response.output_item.added", "item": {"type": "function_call", "call_id": call_id, "name": name}},
        ),
        (
            "response.function_call_arguments.delta",
            {"type": "response.function_call_arguments.delta", "delta": args_json},
        ),
        (
            "response.output_item.done",
            {"type": "response.output_item.done", "item": {"type": "function_call"}},
        ),
        (
            "response.completed",
            {"type": "response.completed", "response": {"usage": {"input_tokens": 50, "output_tokens": 15, "total_tokens": 65}}},
        ),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(pl)}\n\n" for ev, pl in events).encode("utf-8")


def _sse_text(text: str) -> bytes:
    events = [
        ("response.output_item.added", {"type": "response.output_item.added", "item": {"type": "message"}}),
        ("response.output_text.delta", {"type": "response.output_text.delta", "delta": text}),
        ("response.output_item.done", {"type": "response.output_item.done", "item": {"type": "message"}}),
        (
            "response.completed",
            {"type": "response.completed", "response": {"usage": {"input_tokens": 50, "output_tokens": 15, "total_tokens": 65}}},
        ),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(pl)}\n\n" for ev, pl in events).encode("utf-8")


class _MockResponsesServer:
    def __init__(self, turns: list[bytes]) -> None:
        self.turns = turns
        self._lock = threading.Lock()
        self._idx = 0
        parent = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                if length > 0:
                    self.rfile.read(length)
                with parent._lock:
                    idx = parent._idx
                    parent._idx += 1
                body = parent.turns[idx] if idx < len(parent.turns) else _sse_text("EXTRA_TURN")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                self.wfile.flush()

        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    def __enter__(self) -> "_MockResponsesServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2.0)


def check_fabric_tool_cards(bin_path: str, repo_root: str) -> tuple[bool, str, dict]:
    turns = [
        _sse_tool_call(
            "fc_bm_pty_1",
            "bloodmode",
            {"script": "local r = call_tool('ls', '{}'); print('PTY-LUA-OUTPUT-MARKER'); return r"},
        ),
        _sse_text("FABRIC-CARDS-DONE"),
    ]
    with tempfile.TemporaryDirectory(prefix="bloodypi-pty-fabric-") as agent_dir, _MockResponsesServer(turns) as srv:
        with open(os.path.join(agent_dir, "models.json"), "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "providers": {
                        "mock-openai": {
                            "baseUrl": f"http://127.0.0.1:{srv.port}/v1",
                            "api": "openai-responses",
                            "models": [
                                {
                                    "id": "mock-responses-1",
                                    "name": "Mock Responses 1",
                                    "reasoning": False,
                                    "contextWindow": 32768,
                                    "maxTokens": 4096,
                                }
                            ],
                        }
                    }
                },
                fh,
            )
        with open(os.path.join(agent_dir, "auth.json"), "w", encoding="utf-8") as fh:
            json.dump({"mock-openai": {"type": "api_key", "key": "sk-mock-synthetic"}}, fh)
        with open(os.path.join(agent_dir, "settings.json"), "w", encoding="utf-8") as fh:
            fh.write("{}\n")

        sess = PtySession(
            [
                bin_path,
                "--offline",
                "--no-session",
                "--provider",
                "mock-openai",
                "--model",
                "mock-responses-1",
            ],
            rows=36,
            cols=100,
            cwd=repo_root,
            env_extra={"BLOODYPI_AGENT_DIR": agent_dir},
        )
        try:
            if not wait_for_ready(sess):
                return False, "TUI failed to start with mock-openai", {}
            sess.drain(0.2)
            errors: list[str] = []

            sess.send_text("run bloodmode check\r")
            if not sess.read_until(lambda t: "FABRIC-CARDS-DONE" in t.text(), timeout=8.0):
                tail = " | ".join(ln.strip() for ln in sess.term.lines()[-8:] if ln.strip())
                return False, f"bloodmode turn did not complete (tail={tail!r})", {}
            sess.drain(0.25)

            compact_txt = sess.term.text()
            if "bloodmode" not in compact_txt or "1 calls" not in compact_txt:
                errors.append("compact bloodmode tool card header missing ('bloodmode · 1 calls')")
            if "PTY-LUA-OUTPUT-MARKER" in compact_txt:
                errors.append("bloodmode output leaked before Ctrl+O expansion")

            sess.send(b"\x0f")  # Ctrl+O expand
            if not sess.read_until(lambda t: "PTY-LUA-OUTPUT-MARKER" in t.text(), timeout=2.5):
                errors.append("Ctrl+O did not expand bloodmode tool card to show Lua output")

            ok = len(errors) == 0
            return ok, "fabric bloodmode tool card compact + Ctrl+O expansion OK" if ok else "; ".join(errors), {}
        finally:
            sess.close()


CHECKS: list[tuple[str, Callable[[str, str], tuple[bool, str, dict]]]] = [
    ("startup", check_startup),
    ("editor_shortcuts", check_editor_shortcuts),
    ("configured_shortcuts", check_configured_shortcuts),
    ("bash_and_scroll", check_bash_and_scroll),
    ("collapsed_cards_and_scrollbar_drag", check_collapsed_cards_and_scrollbar_drag),
    ("overlays_and_eggs", check_overlays_and_eggs),
    ("fabric_tool_cards", check_fabric_tool_cards),
    ("cli_rpc_export", check_cli_rpc_export),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify ./bloodypi via PTY and CLI/RPC.")
    parser.add_argument("--bin", default="./bloodypi", help="Path to bloodypi binary")
    parser.add_argument("--filter", default="", help="Run only checks matching substring")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "..", "..", "..", ".."))
    bin_path = args.bin if os.path.isabs(args.bin) else os.path.abspath(os.path.join(repo_root, args.bin))

    if not os.path.isfile(bin_path) or not os.access(bin_path, os.X_OK):
        msg = f"Binary not found or not executable: {bin_path}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg, "results": []}))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    selected = [(n, fn) for n, fn in CHECKS if not args.filter or args.filter in n]
    if not selected:
        print(f"No checks matched --filter {args.filter!r}", file=sys.stderr)
        return 2

    global _SYNTHETIC_AGENT_DIR
    results: list[dict] = []
    all_ok = True
    with tempfile.TemporaryDirectory(prefix="bloodypi-verify-agent-") as synth_dir:
        with open(os.path.join(synth_dir, "auth.json"), "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "openai-codex": {
                        "type": "oauth",
                        "access": "synthetic-verify-token",
                        "refresh": "synthetic-refresh",
                        "expires": 4102444800000,
                        "accountId": "acct-verify",
                    },
                    "anthropic": {
                        "type": "api_key",
                        "key": "sk-ant-synthetic-verify",
                    },
                },
                fh,
            )
        with open(os.path.join(synth_dir, "settings.json"), "w", encoding="utf-8") as fh:
            fh.write("{}\n")
        _SYNTHETIC_AGENT_DIR = synth_dir
        try:
            for name, fn in selected:
                t0 = time.monotonic()
                try:
                    ok, message, details = fn(bin_path, repo_root)
                except Exception as exc:
                    ok, message, details = False, f"exception: {exc}", {}
                elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
                if not ok:
                    all_ok = False
                results.append(
                    {
                        "name": name,
                        "status": "PASS" if ok else "FAIL",
                        "elapsed_ms": elapsed_ms,
                        "message": message,
                        "details": details,
                    }
                )
        finally:
            _SYNTHETIC_AGENT_DIR = None

    if args.json:
        print(json.dumps({"ok": all_ok, "results": results}, indent=2))
    else:
        name_w = max(len(r["name"]) for r in results)
        for r in results:
            print(f"{r['status']:<4}  {r['name']:<{name_w}}  {r['elapsed_ms']:>7.1f}ms  {r['message']}")
        passed = sum(1 for r in results if r["status"] == "PASS")
        print(f"\nSummary: {passed}/{len(results)} passed")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
