## serial_mcp

一个基于 MCP 的串口调试方案，采用 **Linux 客户端 + Windows 串口代理** 架构：

- Linux 侧运行 MCP Server：`server.py`
- Windows 侧运行串口 HTTP 代理：`windows_serial_proxy.py`

MCP 工具调用 `server.py`，`server.py` 再通过 HTTP 转发到 Windows 串口代理完成实际串口收发。

---

## 架构说明

1. Windows 主机连接真实串口设备（如 COM4）
2. Windows 上启动 `windows_serial_proxy.py`（默认监听 `0.0.0.0:5000`）
3. Linux 上启动 `server.py`（作为 MCP Server）
4. MCP 客户端通过 `serial-mcp` 工具访问串口

---

## 文件用途

- `server.py`：MCP Server（Linux 侧）
- `windows_serial_proxy.py`：Windows 串口代理服务
- `requirements.txt`：Linux 侧依赖（MCP + HTTP 客户端）
- `windows_requirements.txt`：Windows 侧依赖（Flask + pyserial）

---

## 部署与运行（一步一步）

### 1) 把文件拷贝到对应机器

建议目录如下：

- Linux：`/home/project/.vscode/mcp-servers/serial_mcp/`
- Windows：`D:\mcp-servers\serial_mcp\`

至少保证：

- Linux 机器有 `server.py`、`requirements.txt`
- Windows 机器有 `windows_serial_proxy.py`、`windows_requirements.txt`

### 2) 在 Windows 安装依赖并启动代理

在 Windows PowerShell 中执行：

```powershell
cd D:\mcp-servers\serial_mcp
py -3 -m pip install -r windows_requirements.txt
py -3 windows_serial_proxy.py
```

看到监听 `http://0.0.0.0:5000` 即表示启动成功。

### 3) 在 Linux 安装依赖

```bash
cd /home/chenwenchun/rk3576-w-new/.vscode/mcp-servers/serial_mcp/
python3 -m pip install -r requirements.txt
```

---

## MCP 配置（你可直接用）

把下面片段放到 MCP 客户端配置中：

```json
"serial-mcp": {
  "command": "python3",
  "args": [
    "/home/project/.vscode/mcp-servers/serial_mcp/server.py"
  ],
  "env": {
    "SERIAL_PROXY_URL": "http://172.25.120.5:5000",
    "SERIAL_INIT_COMMANDS": "dmesg -n1"
  }
}
```

说明：

- `SERIAL_PROXY_URL` 必须是 **Linux 能访问到的 Windows IP:端口**
- `SERIAL_INIT_COMMANDS` 会在 `serial_open` 成功后自动逐条执行（用 `;` 分隔）

---

## 可用工具

- `serial_list_ports`：列出 Windows 可用串口
- `serial_open`：打开串口
- `serial_close`：关闭串口
- `serial_write`：写串口
- `serial_read`：读串口
- `serial_command`：发命令并读响应
- `serial_status`：查看连接状态

---

## 手动排错

### Windows 侧 API 自检

启动 `windows_serial_proxy.py` 后，用浏览器或 curl 访问：

- `http://<windows-ip>:5000/status`
- `http://<windows-ip>:5000/list`

### Linux 侧语法检查

```bash
python3 -m py_compile server.py
```

---

## 常见故障排查

### 1) 串口被占用（最常见）

现象：

- 调用 `serial_open` 失败
- Windows 代理日志提示类似 `Access is denied`、`could not open port 'COM4'`

原因：

- `COM4` 同一时刻只能被一个进程占用；如果串口调试助手（如串口工具、烧录工具）已经打开了 COM4，AI 侧就无法再打开。

处理方法：

1. 先关闭当前占用 COM4 的软件（例如串口助手、烧录工具、IDE 插件串口监视器）。
2. 再让 MCP 调用 `serial_open`。
3. 如果你必须继续使用现有串口软件，则不要让 AI 侧同时打开同一个 COM 口（两者只能二选一）。

---

## 环境变量

### `server.py`

- `SERIAL_PROXY_URL`：代理地址，默认 `http://127.0.0.1:5000`
- `SERIAL_INIT_COMMANDS`：初始化命令，默认 `imbug 1379;dmesg -n1`

---

## 许可证

MIT，见 `LICENSE`。

