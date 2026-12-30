"""Relay Ubuntu loopback port 1235 to LM Studio on Windows loopback."""

import asyncio
import base64
from contextlib import suppress


WINDOWS_POWERSHELL = (
    "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
)
WINDOWS_RELAY = r"""
$ErrorActionPreference = 'Stop'
$client = [System.Net.Sockets.TcpClient]::new('127.0.0.1', 1234)
try {
    $stream = $client.GetStream()
    $upload = [Console]::OpenStandardInput().CopyToAsync($stream)
    $download = $stream.CopyToAsync([Console]::OpenStandardOutput())
    $index = [Threading.Tasks.Task]::WaitAny($upload, $download)
    if ($index -eq 0) {
        [void]$upload.GetAwaiter().GetResult()
        $client.Client.Shutdown([Net.Sockets.SocketShutdown]::Send)
    }
    [void]$download.GetAwaiter().GetResult()
} finally {
    $client.Dispose()
}
"""


async def copy(source, destination):
    while chunk := await source.read(65536):
        destination.write(chunk)
        await destination.drain()


async def relay(reader, writer):
    windows = None
    tasks = set()
    try:
        command = base64.b64encode(WINDOWS_RELAY.encode("utf-16-le")).decode("ascii")
        windows = await asyncio.create_subprocess_exec(
            WINDOWS_POWERSHELL,
            "-NoProfile",
            "-NonInteractive",
            "-WindowStyle",
            "Hidden",
            "-EncodedCommand",
            command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
        )
        upload = asyncio.create_task(copy(reader, windows.stdin))
        download = asyncio.create_task(copy(windows.stdout, writer))
        tasks = {upload, download}
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
        if upload in done:
            windows.stdin.close()
            await download
    except (BrokenPipeError, ConnectionResetError):
        pass
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if windows is not None and windows.returncode is None:
            with suppress(ProcessLookupError):
                windows.terminate()
            await windows.wait()
        writer.close()
        with suppress(BrokenPipeError, ConnectionResetError):
            await writer.wait_closed()


async def main():
    server = await asyncio.start_server(relay, "127.0.0.1", 1235)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
