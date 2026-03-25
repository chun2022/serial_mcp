#!/usr/bin/env python3
"""
串口 MCP Server (Linux 端)
通过网络访问 Windows 上的串口代理服务
"""
import os
import httpx
from pydantic import BaseModel, Field, ConfigDict
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("serial_mcp")

SERIAL_PROXY_URL = os.getenv("SERIAL_PROXY_URL", "http://127.0.0.1:5000")
SERIAL_INIT_COMMANDS = [
    command.strip()
    for command in os.getenv("SERIAL_INIT_COMMANDS", "imbug 1379;dmesg -n1").split(";")
    if command.strip()
]


class OpenPortInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    port: str = Field(default="COM4", description="串口名称，如 COM4")
    baudrate: int = Field(default=1500000, description="波特率")
    timeout: float = Field(default=1.0, description="读取超时(秒)")


class WriteInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    data: str = Field(..., description="要发送的数据")
    add_newline: bool = Field(default=True, description="是否自动添加换行符")


class ReadInput(BaseModel):
    lines: int = Field(default=10, description="读取行数", ge=1, le=1000)
    timeout: float = Field(default=2.0, description="读取超时(秒)")


async def _proxy_request(endpoint: str, method: str = "GET", **kwargs) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.request(method, f"{SERIAL_PROXY_URL}/{endpoint}", timeout=30.0, **kwargs)
        return response.json()


@mcp.tool(name="serial_list_ports", annotations={"readOnlyHint": True})
async def serial_list_ports() -> str:
    '''列出 Windows 上所有可用串口'''
    try:
        data = await _proxy_request("list")
        ports = data.get("ports", [])
        if not ports:
            return "未发现可用串口"
        lines = ["可用串口:"]
        for p in ports:
            lines.append(f"- {p['device']}: {p['description']}")
        return "\n".join(lines)
    except Exception as e:
        return f"Error: 无法连接 Windows 代理服务 ({SERIAL_PROXY_URL}): {e}"


@mcp.tool(name="serial_open", annotations={"readOnlyHint": False})
async def serial_open(params: OpenPortInput) -> str:
    '''打开串口连接'''
    try:
        data = await _proxy_request("open", "POST", json={
            "port": params.port,
            "baudrate": params.baudrate,
            "timeout": params.timeout
        })
        if data.get("status") == "ok":
            init_failed = []
            for init_command in SERIAL_INIT_COMMANDS:
                init_result = await _proxy_request("command", "POST", json={
                    "data": init_command,
                    "add_newline": True
                })
                if init_result.get("status") != "ok":
                    init_failed.append(init_command)

            if init_failed:
                return (
                    f"已打开 {params.port} (波特率: {params.baudrate})，"
                    f"但初始化命令失败: {', '.join(init_failed)}"
                )

            if SERIAL_INIT_COMMANDS:
                return (
                    f"已打开 {params.port} (波特率: {params.baudrate})，"
                    f"已执行初始化命令: {'; '.join(SERIAL_INIT_COMMANDS)}"
                )

            return f"已打开 {params.port} (波特率: {params.baudrate})"
        return f"Error: {data.get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool(name="serial_close", annotations={"readOnlyHint": False})
async def serial_close() -> str:
    '''关闭串口连接'''
    try:
        data = await _proxy_request("close", "POST")
        return data.get("message", "已关闭")
    except Exception as e:
        return f"Error: {e}"


@mcp.tool(name="serial_write", annotations={"readOnlyHint": False})
async def serial_write(params: WriteInput) -> str:
    '''向串口发送数据'''
    try:
        data = await _proxy_request("write", "POST", json={
            "data": params.data,
            "add_newline": params.add_newline
        })
        if data.get("status") == "ok":
            return f"已发送: {params.data}"
        return f"Error: {data.get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool(name="serial_read", annotations={"readOnlyHint": True})
async def serial_read(params: ReadInput) -> str:
    '''从串口读取数据'''
    try:
        data = await _proxy_request("read", "POST", json={
            "lines": params.lines,
            "timeout": params.timeout
        })
        if data.get("status") == "ok":
            lines = data.get("lines", [])
            if not lines:
                return "无数据"
            return "\n".join(lines)
        return f"Error: {data.get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool(name="serial_command", annotations={"readOnlyHint": False})
async def serial_command(params: WriteInput) -> str:
    '''发送命令并读取响应'''
    try:
        data = await _proxy_request("command", "POST", json={
            "data": params.data,
            "add_newline": params.add_newline
        })
        if data.get("status") == "ok":
            result = [f"命令: {data.get('command', params.data)}", "响应:"]
            response = data.get("response", [])
            if response:
                result.extend(response)
            else:
                result.append("(无响应)")
            return "\n".join(result)
        return f"Error: {data.get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool(name="serial_status", annotations={"readOnlyHint": True})
async def serial_status() -> str:
    '''查看串口连接状态'''
    try:
        data = await _proxy_request("status")
        if data.get("connected"):
            return f"已连接: {data.get('port')}"
        return "未连接"
    except Exception as e:
        return f"Error: 无法连接代理服务: {e}"


@mcp.prompt(
    name="serial-mcp",
    title="Serial MCP",
    description="串口助手：检查状态、按需开串口，并执行串口命令"
)
def serial_mcp_prompt(command: str = "getprop | grep pq") -> str:
    return (
        "你是串口调试助手。"
        "请优先调用 serial_status；若未连接则调用 serial_open（默认 COM4/1500000）；"
        f"然后调用 serial_command 执行: {command}；最后总结关键结果。"
    )


if __name__ == "__main__":
    mcp.run()
