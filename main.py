"""兼容入口：运行游戏或从旧入口导入核心类型。"""

from ai import AIPlayer
from app import main
from board import Board
from constants import *
from network import TCPSocket
from renderer import GameRenderer


if __name__ == "__main__":
    main()
