import socket
from typing import Optional

import streamlit as st


DEFAULT_IP = "192.168.50.11"
DEFAULT_PORT = 2000
DEFAULT_RATIO = 0.65
DEFAULT_TIMEOUT = 0.5


COMMANDS = {
    "forward": "FWD",
    "reverse": "REV",
    "left": "LEFT",
    "right": "RIGHT",
    "hold": "HOLD",
    "stop": "STOP",
}


def send_udp_command(ip: str, port: int, command: str, ratio: Optional[float], timeout: float) -> str:
    payload = command if ratio is None else f"{command} {ratio:.2f}"
    payload_bytes = (payload + "\n").encode("utf-8")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(payload_bytes, (ip, port))
        data, addr = sock.recvfrom(1024)
        return f"{addr[0]}:{addr[1]} -> {data.decode('utf-8', errors='replace').strip()}"
    except socket.timeout:
        return "未收到回复"
    finally:
        sock.close()


def issue_command(label: str, command: str, use_ratio: bool) -> None:
    ratio = st.session_state.ratio if use_ratio else None
    try:
        reply = send_udp_command(
            st.session_state.ip,
            int(st.session_state.port),
            command,
            ratio,
            float(st.session_state.timeout),
        )
        st.session_state.last_command = label
        st.session_state.last_payload = command if ratio is None else f"{command} {ratio:.2f}"
        st.session_state.last_reply = reply
    except Exception as exc:
        st.session_state.last_command = label
        st.session_state.last_payload = command if ratio is None else f"{command} {ratio:.2f}"
        st.session_state.last_reply = f"错误: {exc}"


st.set_page_config(page_title="UDP 小车控制台", page_icon="🎮", layout="centered")

st.session_state.setdefault("ip", DEFAULT_IP)
st.session_state.setdefault("port", DEFAULT_PORT)
st.session_state.setdefault("ratio", DEFAULT_RATIO)
st.session_state.setdefault("timeout", DEFAULT_TIMEOUT)
st.session_state.setdefault("last_command", "-")
st.session_state.setdefault("last_payload", "-")
st.session_state.setdefault("last_reply", "-")

st.title("UDP 小车控制台")
st.caption("通过 UDP 向 MicroPython 控制程序发送以换行结尾的文本命令。")

with st.sidebar:
    st.header("连接配置")
    st.text_input("设备 IP", key="ip")
    st.number_input("端口", min_value=1, max_value=65535, step=1, key="port")
    st.slider("速度比例", min_value=0.55, max_value=0.80, step=0.01, key="ratio")
    st.slider("回复超时（秒）", min_value=0.1, max_value=3.0, step=0.1, key="timeout")
    st.caption("支持命令：FWD、REV、LEFT、RIGHT、HOLD、STOP")

status_col1, status_col2 = st.columns(2)
with status_col1:
    st.metric("最近操作", st.session_state.last_command)
with status_col2:
    st.metric("发送内容", st.session_state.last_payload)

st.text_area("设备回复", value=st.session_state.last_reply, height=100, disabled=True)

row1 = st.columns(3)
with row1[1]:
    if st.button("前进", use_container_width=True):
        issue_command("前进", COMMANDS["forward"], use_ratio=True)

row2 = st.columns(3)
with row2[0]:
    if st.button("左转", use_container_width=True):
        issue_command("左转", COMMANDS["left"], use_ratio=True)
with row2[1]:
    if st.button("停止", type="primary", use_container_width=True):
        issue_command("停止", COMMANDS["stop"], use_ratio=False)
with row2[2]:
    if st.button("右转", use_container_width=True):
        issue_command("右转", COMMANDS["right"], use_ratio=True)

row3 = st.columns(3)
with row3[1]:
    if st.button("后退", use_container_width=True):
        issue_command("后退", COMMANDS["reverse"], use_ratio=True)

st.divider()

extra_col1, extra_col2 = st.columns(2)
with extra_col1:
    if st.button("航向保持", use_container_width=True):
        issue_command("航向保持", COMMANDS["hold"], use_ratio=True)
with extra_col2:
    custom_command = st.text_input("自定义命令", placeholder="例如：FWD 0.60 或 STOP")
    if st.button("发送自定义命令", use_container_width=True):
        try:
            parts = custom_command.strip().split()
            if not parts:
                raise ValueError("命令不能为空")
            command = parts[0].upper()
            ratio = None
            if len(parts) > 1:
                ratio = float(parts[1])
            reply = send_udp_command(
                st.session_state.ip,
                int(st.session_state.port),
                command,
                ratio,
                float(st.session_state.timeout),
            )
            st.session_state.last_command = "自定义命令"
            st.session_state.last_payload = custom_command.strip()
            st.session_state.last_reply = reply
        except Exception as exc:
            st.session_state.last_command = "自定义命令"
            st.session_state.last_payload = custom_command.strip() or "-"
            st.session_state.last_reply = f"错误: {exc}"
