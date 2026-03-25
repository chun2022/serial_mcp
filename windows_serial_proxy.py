#!/usr/bin/env python3
"""
Windows 串口代理服务
在 Windows 上运行，提供 HTTP API 供远程访问串口
"""
from flask import Flask, request, jsonify
import serial
import serial.tools.list_ports
from typing import Optional
from datetime import datetime

app = Flask(__name__)
_connection: Optional[serial.Serial] = None


def log(msg: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


@app.route('/list', methods=['GET'])
def list_ports():
    ports = serial.tools.list_ports.comports()
    log(f"[LIST] 发现 {len(ports)} 个串口")
    for p in ports:
        log(f"  - {p.device}: {p.description}")
    return jsonify({
        'ports': [{'device': p.device, 'description': p.description} for p in ports]
    })


@app.route('/open', methods=['POST'])
def open_port():
    global _connection
    data = request.json or {}
    port = data.get('port', 'COM4')
    baudrate = data.get('baudrate', 1500000)
    timeout = data.get('timeout', 1.0)
    
    log(f"[OPEN] 请求打开 {port}, 波特率={baudrate}, 超时={timeout}s")
    
    if _connection and _connection.is_open:
        log(f"[OPEN] 关闭已有连接: {_connection.port}")
        _connection.close()
    
    try:
        _connection = serial.Serial(port=port, baudrate=baudrate, timeout=timeout)
        log(f"[OPEN] 成功打开 {port}")
        return jsonify({'status': 'ok', 'message': f'Opened {port}'})
    except Exception as e:
        log(f"[OPEN] 失败: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/close', methods=['POST'])
def close_port():
    global _connection
    if _connection and _connection.is_open:
        log(f"[CLOSE] 关闭 {_connection.port}")
        _connection.close()
        _connection = None
        return jsonify({'status': 'ok', 'message': 'Closed'})
    log("[CLOSE] 串口未打开")
    return jsonify({'status': 'ok', 'message': 'Not open'})


@app.route('/write', methods=['POST'])
def write_data():
    global _connection
    if not _connection or not _connection.is_open:
        log("[WRITE] 错误: 串口未打开")
        return jsonify({'status': 'error', 'message': 'Port not open'}), 400
    
    data = request.json or {}
    text = data.get('data', '')
    add_newline = data.get('add_newline', True)
    
    original_text = text
    if add_newline and not text.endswith('\r\n'):
        text = text.rstrip('\r\n') + '\r\n'
    
    try:
        raw_bytes = text.encode('utf-8')
        log(f"[WRITE] 原始内容: '{original_text}'")
        log(f"[WRITE] 实际发送: {raw_bytes} (hex: {raw_bytes.hex()})")
        _connection.write(raw_bytes)
        log(f"[WRITE] 发送成功, 共 {len(raw_bytes)} 字节")
        return jsonify({'status': 'ok', 'message': f'Sent: {original_text}'})
    except Exception as e:
        log(f"[WRITE] 失败: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/read', methods=['POST'])
def read_data():
    global _connection
    if not _connection or not _connection.is_open:
        log("[READ] 错误: 串口未打开")
        return jsonify({'status': 'error', 'message': 'Port not open'}), 400
    
    data = request.json or {}
    lines_count = data.get('lines', 10)
    timeout = data.get('timeout', 2.0)
    
    log(f"[READ] 请求读取 {lines_count} 行, 超时={timeout}s")
    
    try:
        old_timeout = _connection.timeout
        _connection.timeout = timeout
        lines = []
        for i in range(lines_count):
            line = _connection.readline()
            if line:
                decoded = line.decode('utf-8', errors='replace').rstrip()
                lines.append(decoded)
                log(f"[READ] 第{i+1}行: '{decoded}' (raw: {line.hex()})")
            else:
                log(f"[READ] 第{i+1}行: 超时无数据")
                break
        _connection.timeout = old_timeout
        log(f"[READ] 共读取 {len(lines)} 行")
        return jsonify({'status': 'ok', 'lines': lines})
    except Exception as e:
        log(f"[READ] 失败: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/command', methods=['POST'])
def send_command():
    global _connection
    if not _connection or not _connection.is_open:
        log("[CMD] 错误: 串口未打开")
        return jsonify({'status': 'error', 'message': 'Port not open'}), 400
    
    data = request.json or {}
    cmd = data.get('data', '')
    add_newline = data.get('add_newline', True)
    
    original_cmd = cmd
    if add_newline and not cmd.endswith('\r\n'):
        cmd = cmd.rstrip('\r\n') + '\r\n'
    
    try:
        raw_bytes = cmd.encode('utf-8')
        log(f"[CMD] ========== 发送命令 ==========")
        log(f"[CMD] 原始命令: '{original_cmd}'")
        log(f"[CMD] 实际发送: {raw_bytes} (hex: {raw_bytes.hex()})")
        _connection.write(raw_bytes)
        log(f"[CMD] 发送成功, 共 {len(raw_bytes)} 字节")
        
        import time
        time.sleep(0.5)
        log(f"[CMD] 等待 0.5s 后读取响应...")
        
        lines = []
        _connection.timeout = 0.5
        for i in range(50):
            line = _connection.readline()
            if line:
                decoded = line.decode('utf-8', errors='replace').rstrip()
                lines.append(decoded)
                log(f"[CMD] 响应第{i+1}行: '{decoded}'")
            else:
                break
        
        log(f"[CMD] 共收到 {len(lines)} 行响应")
        log(f"[CMD] ==============================")
        return jsonify({'status': 'ok', 'command': original_cmd, 'response': lines})
    except Exception as e:
        log(f"[CMD] 失败: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/status', methods=['GET'])
def status():
    global _connection
    if _connection and _connection.is_open:
        log(f"[STATUS] 已连接: {_connection.port}")
        return jsonify({'status': 'ok', 'connected': True, 'port': _connection.port})
    log("[STATUS] 未连接")
    return jsonify({'status': 'ok', 'connected': False})


if __name__ == '__main__':
    print("=" * 50)
    print("串口代理服务 (调试模式)")
    print("=" * 50)
    print("访问地址: http://0.0.0.0:5000")
    print("按 Ctrl+C 停止")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=False)
