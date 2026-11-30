"""基于换行分帧 JSON 的 TCP 对战连接。"""

import json
import queue
import socket
import threading

import constants
from constants import PORT


class TCPSocket:
    def __init__(self,ip="127.0.0.1", port=PORT):
        self.msg_queue = queue.Queue()
        self.running = True
        self._conn=None
        self.peer_ip=ip
        self.port=port
        self._recv_buf=""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if constants.IS_HOST:
            # 主机模式：后台运行_host_loop，不阻塞主线程
            threading.Thread(target=self._host_loop, daemon=True).start()
        else:
            # 客户端模式：后台运行_client_loop
            threading.Thread(target=self._client_loop, daemon=True).start()

    def _host_loop(self):
        """主机模式：监听+等待连接"""
        self.sock.bind(("0.0.0.0", PORT))
        self.sock.listen(1)
        print("主机已启动，等待客机连接...")
        while self.running:  # 外层循环：连接断开后回到监听
            try:
                self._conn, peer_address = self.sock.accept()
                print(f"客机已连接：{peer_address}")
                self._recv_loop()  # 本次连接断开后，循环继续等待
                print("连接断开，等待重新连接...")
            except Exception as error:
                print(f"监听异常：{error}")
                break
    def _client_loop(self):
        """客机模式：主动连接主机"""
        try:
            self.sock.connect((self.peer_ip, self.port))
            self._conn = self.sock
            print("连接主机成功")
            self._recv_loop()
        except Exception as error:
            print(f"连接失败：{error}")

    def _recv_loop(self):
        """通用接收循环：处理粘包，按行拆分消息"""
        while self.running:
            try:
                received_data = self._conn.recv(1024)
                if not received_data:
                    print("对方主动关闭了连接")
                    break
                # 追加到缓冲区，按换行符拆分完整消息
                self._recv_buf += received_data.decode("utf-8")
                while "\n" in self._recv_buf:
                    message_line, self._recv_buf = self._recv_buf.split("\n", 1)
                    if message_line.strip():
                        decoded_message = json.loads(message_line)
                        self.msg_queue.put(decoded_message)
            except Exception as error:
                print(f"接收异常，连接断开：{error}")  # 打印具体错误
                break
        print("连接已断开")

    def send(self, msg_dict):
        """主线程调用：发送字典消息，自动加换行分隔"""
        if not self._conn:
            return
        try:
            encoded_message = (json.dumps(msg_dict) + "\n").encode("utf-8")
            self._conn.sendall(encoded_message)
        except Exception as error:
            print(f"发送失败：{error}")

    def close(self):
        self.running = False
        if self._conn:
            self._conn.close()
        self.sock.close()

