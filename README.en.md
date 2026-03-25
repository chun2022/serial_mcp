## serial_mcp

A serial debugging solution based on MCP, using a **Linux client + Windows serial proxy** architecture:

- Linux side runs MCP server: `server.py`
- Windows side runs serial HTTP proxy: `windows_serial_proxy.py`

Your MCP client calls `server.py`, and `server.py` forwards requests to the Windows proxy over HTTP for actual serial I/O.

---

## Architecture

1. Connect the real serial device to the Windows machine (for example, COM4)
2. Start `windows_serial_proxy.py` on Windows (default: `0.0.0.0:5000`)
3. Start `server.py` on Linux (as MCP server)
4. Access serial tools via MCP (`serial-mcp`)

---

## File Roles

- `server.py`: MCP server (Linux side)
- `windows_serial_proxy.py`: Windows serial proxy service
- `requirements.txt`: Linux dependencies (MCP + HTTP client)
- `windows_requirements.txt`: Windows dependencies (Flask + pyserial)

---

## Deployment & Run (Step by Step)

### 1) Copy files to each machine

Recommended paths:

- Linux: `/home/project/.vscode/mcp-servers/serial_mcp/`
- Windows: `D:\mcp-servers\serial_mcp\`

At minimum:

- Linux machine has `server.py`, `requirements.txt`
- Windows machine has `windows_serial_proxy.py`, `windows_requirements.txt`

### 2) Install dependencies and start proxy on Windows

Run in Windows PowerShell:

```powershell
cd D:\mcp-servers\serial_mcp
py -3 -m pip install -r windows_requirements.txt
py -3 windows_serial_proxy.py
```

If you see it listening on `http://0.0.0.0:5000`, startup is successful.

### 3) Install dependencies on Linux

```bash
cd /home/project/.vscode/mcp-servers/serial_mcp/
python3 -m pip install -r requirements.txt
```

---

## MCP Configuration (Ready to Use)

Put this snippet into your MCP client config:

```json
"serial-mcp": {
  "command": "python3",
  "args": [
    "/home/project/.vscode/mcp-servers/serial_mcp/server.py"
  ],
  "env": {
    "SERIAL_PROXY_URL": "http://172.25.120.5:5000",
    "SERIAL_INIT_COMMANDS": "imbug 1379;dmesg -n1"
  }
}
```

Notes:

- `SERIAL_PROXY_URL` must be reachable from Linux (`Windows-IP:port`)
- `SERIAL_INIT_COMMANDS` runs automatically after `serial_open` succeeds (split by `;`)

---

## Available Tools

- `serial_list_ports`: list available Windows serial ports
- `serial_open`: open serial port
- `serial_close`: close serial port
- `serial_write`: write data
- `serial_read`: read data
- `serial_command`: send command and read response
- `serial_status`: check connection status

---

## Troubleshooting

### 1) Serial port is occupied (most common)

Symptoms:

- `serial_open` fails
- Windows proxy logs show `Access is denied` or `could not open port 'COM4'`

Cause:

- One COM port can only be opened by one process at a time.
- If a serial terminal/flashing tool/IDE serial monitor is already using COM4, AI (MCP side) cannot open it.

How to fix:

1. Close the software currently using COM4.
2. Retry `serial_open` from MCP.
3. If you must keep the serial tool open, do not open the same COM port from AI at the same time (choose one side only).

### 2) Windows proxy reachable check

After starting `windows_serial_proxy.py`, test:

- `http://<windows-ip>:5000/status`
- `http://<windows-ip>:5000/list`

### 3) Linux syntax check

```bash
python3 -m py_compile server.py
```

---

## Environment Variables

### `server.py`

- `SERIAL_PROXY_URL`: proxy address, default `http://127.0.0.1:5000`
- `SERIAL_INIT_COMMANDS`: init commands, default `imbug 1379;dmesg -n1`

---

## License

MIT, see `LICENSE`.
