#!/usr/bin/env python3
"""Zero-dependency LOCAL-ONLY fake SMTP catcher for testing OTPs & Magic Links without Docker.

Binds strictly to 127.0.0.1 (never exposed to LAN/Internet).
Prints every received email (including 6-digit OTP & Magic Link URL) directly to stdout.
NEVER use in staging or production.
"""
from __future__ import annotations

import asyncio
import email
import os
from email.policy import default

HOST = "127.0.0.1"
PORT = int(os.getenv("DEV_SMTP_PORT", "1025"))


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    writer.write(b"220 pramaan-local-dev-smtp ESMTP Ready\r\n")
    await writer.drain()
    in_data = False
    data_lines: list[bytes] = []

    try:
        while True:
            raw = await reader.readline()
            if not raw:
                break
            if in_data:
                if raw in (b".\r\n", b".\n"):
                    in_data = False
                    payload = b"".join(data_lines)
                    data_lines.clear()
                    msg = email.message_from_bytes(payload, policy=default)
                    print("\n" + "=" * 64, flush=True)
                    print(f"[DEV SMTP] To      : {msg.get('To', '')}", flush=True)
                    print(f"[DEV SMTP] Subject : {msg.get('Subject', '')}", flush=True)
                    print("-" * 64, flush=True)
                    body = msg.get_body(preferencelist=("plain", "html"))
                    print(body.get_content() if body else payload.decode("utf-8", errors="replace"), flush=True)
                    print("=" * 64 + "\n", flush=True)
                    writer.write(b"250 OK: queued (dev catcher)\r\n")
                    await writer.drain()
                else:
                    data_lines.append(raw[1:] if raw.startswith(b"..") else raw)
                continue

            cmd = raw.decode("utf-8", errors="replace").strip()
            upper = cmd.upper()
            if upper.startswith(("EHLO", "HELO")):
                writer.write(b"250-pramaan-local-dev-smtp\r\n250 OK\r\n")
            elif upper.startswith(("MAIL FROM", "RCPT TO", "RSET", "NOOP")):
                writer.write(b"250 OK\r\n")
            elif upper == "DATA":
                in_data = True
                writer.write(b"354 End data with <CR><LF>.<CR><LF>\r\n")
            elif upper == "QUIT":
                writer.write(b"221 Bye\r\n")
                await writer.drain()
                break
            else:
                writer.write(b"250 OK\r\n")
            await writer.drain()
    finally:
        writer.close()
        await writer.wait_closed()


async def main() -> None:
    server = await asyncio.start_server(handle_client, HOST, PORT)
    print(f"[DEV SMTP] Local fake SMTP listening on {HOST}:{PORT} (localhost only)", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
