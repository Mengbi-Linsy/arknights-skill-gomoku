"""游戏应用初始化、状态机与主循环。"""

import os
import random
import sys
from pathlib import Path
from dataclasses import replace
from tkinter import Tk, simpledialog
from typing import Optional

import pygame
from branding import GAME_TITLE
import constants
from ai import AIPlayer
from board import Board
from constants import *
from network import TCPSocket
from game_view import GameView
from debug_tools import DEBUG_STAGE_LEVELS, DEBUG_TEST_SEQUENCE
from ui_settings import Settings, settings_path
from ui_viewport import WindowViewport
from ui_widgets import DebugPanel, SettingsEditor


def _synchronize_host_seed_state(board: Board, network_connection: TCPSocket) -> None:
    """Apply the host's seed spread and send the same cells to the peer."""
    newly_spread_seeds = board.spread_seeds()
    for seed_row, seed_col in newly_spread_seeds:
        network_connection.send({
            "type": "skill",
            "row": seed_row,
            "col": seed_col,
            "name": "PLANT",
        })
    board.wither_seeds()
    if newly_spread_seeds:
        print(f"🌿 种子蔓延！新增 {len(newly_spread_seeds)} 颗种子：{newly_spread_seeds}")




class GameApplication:
    """Own the live game state and coordinate menu, turns, networking, and drawing."""

    def _enter_menu_mode(self, selected_mode: str) -> None:
        self.game_mode = selected_mode
        self.renderer.mode = selected_mode
        self._set_music(self._game_music_path())
        print(f"\n{'='*50}")
        if selected_mode == 'normal':
            print("进入【普通模式】- 经典关卡闯关")
            self._initialize_level()
        elif selected_mode == 'blitz':
            print("进入【快棋模式】- 5秒落子时限")
            self._initialize_level()
        elif selected_mode == 'pvp':
            print("进入【本地双人对战】- 纯净1v1")
            self._initialize_level()
        elif selected_mode == 'net':
            print("进入【网络模式】-网络对战")
            self._initialize_network_game()
        print(f"{'='*50}")

    def _process_main_menu_frame(self) -> bool:
        if self.game_state == GameState.MAIN_MENU:
            self._set_music(self.renderer.menu_music_path or self._game_music_path())
            event_ui = None if self.renderer.old else getattr(self.renderer, "event_ui", None)
            if event_ui is not None and hasattr(event_ui, "ticket_tear_ready") and not self.settings_editor:
                ready_mode = event_ui.ticket_tear_ready()
                if ready_mode is not None:
                    self._enter_menu_mode(ready_mode)
                    return True

            self.renderer.draw_main_menu()
            if self.settings_editor:
                self.settings_editor.draw(self.renderer.ui)
            self.renderer.present()
            self.clock.tick(60)

            for event in self.renderer.events():
                if event.type == pygame.QUIT:
                    self.running = False
                elif self.settings_editor:
                    self._handle_settings_event(event)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if event_ui is not None and getattr(event_ui, "pending_tear_mode", None) is not None:
                            event_ui.cancel_ticket_tear()
                        else:
                            self.running = False
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        if event_ui is not None and getattr(event_ui, "pending_tear_mode", None) is not None:
                            self._enter_menu_mode(event_ui.finish_ticket_tear())
                            return True
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1 and self.renderer.settings_hit(event.pos):
                        if event_ui is not None and hasattr(event_ui, "cancel_ticket_tear"):
                            event_ui.cancel_ticket_tear()
                        self.settings_skin_before_edit = self.renderer.skin
                        draft = replace(self.settings, skin=self.renderer.skin)
                        self.settings_editor = SettingsEditor(
                            draft, self.renderer.themes, debug_unlocked=self.debug_mode
                        )
                        continue
                    if event.button == 1 and self.renderer.exit_hit(event.pos):
                        self.running = False
                        continue
                    if event_ui is not None and getattr(event_ui, "pending_tear_mode", None) is not None:
                        self._enter_menu_mode(event_ui.finish_ticket_tear())
                        return True
                    mouse_x, mouse_y = self.renderer.local_position(event.pos)
                    selected_mode = self.renderer.get_menu_click(mouse_x, mouse_y)
                    if selected_mode is not None:
                        if event_ui is not None and hasattr(event_ui, "start_ticket_tear"):
                            event_ui.start_ticket_tear(selected_mode)
                        else:
                            self._enter_menu_mode(selected_mode)
            return True
        return False

    def _handle_settings_event(self, event) -> None:
        editor = self.settings_editor
        action = editor.event(event)
        if action == "preview":
            active = self.renderer.select(editor.draft.skin)
            if active != editor.draft.skin:
                editor.draft = replace(editor.draft, skin=active)
                editor.page = min(editor.page, editor.pages - 1)
                editor.error = "皮肤资源不可用，已切回旧皮肤"
            else:
                editor.error = ""
            if self.game_state == GameState.MAIN_MENU:
                self._set_music(self.renderer.menu_music_path or self._game_music_path())
        elif action == "cancel":
            self.renderer.select(self.settings_skin_before_edit)
            self.settings_editor = None
            self._set_music(self.renderer.menu_music_path or self._game_music_path())
            self.renderer.draw_main_menu()
        elif action == "apply":
            if self._save_settings(editor.draft):
                self.sound_effect_volume = self.settings.effects
                self._apply_audio_levels()
                self.settings_editor = None
                self.renderer.draw_main_menu()
            else:
                editor.error = "保存失败，请重试"
        elif action == "debug_authenticated":
            if not self.debug_mode:
                self.debug_previous_skin = self.renderer.skin
            self.debug_mode = True
            self.renderer.debug_mode = True
            editor.debug_unlocked = True
            editor.debug_panel_open = True
        elif action == "debug_start":
            level = editor.selected_debug_level
            self.settings_editor = None
            self._start_debug_level(level)
        elif action == "debug_disable":
            self.debug_mode = False
            self.renderer.debug_mode = False
            editor.debug_unlocked = False
            editor.debug_panel_open = False
        elif action == "debug_close":
            editor.debug_panel_open = False

    def _save_settings(self, settings) -> bool:
        try:
            settings.save(self.settings_file)
        except OSError as error:
            print(f"[设置] 保存失败：{error}")
            return False
        self.settings = settings
        return True

    def _apply_audio_levels(self) -> None:
        try:
            pygame.mixer.music.set_volume(self.music_volume * self.settings.master)
        except pygame.error:
            pass
        self.renderer.set_effect_volume(self.sound_effect_volume * self.settings.master)

    @staticmethod
    def _game_music_path() -> Path:
        return Path(SOUND_DIR) / "bgm.mp3"

    def _set_music(self, path) -> None:
        if not pygame.mixer.get_init():
            return
        track = Path(path)
        if getattr(self, "current_music_path", None) == track:
            return
        try:
            pygame.mixer.music.load(str(track))
            pygame.mixer.music.set_volume(self.music_volume * self.settings.master)
            pygame.mixer.music.play(-1)
            self.current_music_path = track
        except (pygame.error, OSError) as error:
            print(f"[音频] {track.name} 加载失败：{error}")

    def _start_debug_level(self, level) -> None:
        self.debug_mode = True
        if level in DEBUG_STAGE_LEVELS and not self.renderer.has_character_theme:
            if not hasattr(self, "debug_previous_skin"):
                self.debug_previous_skin = self.renderer.skin
            character_theme = next(
                (key for key, theme in self.renderer.themes.items() if theme.event_ui),
                self.renderer.skin,
            )
            self.renderer.select(character_theme)
        self.renderer.debug_mode = True
        self.game_mode = "normal"
        self.renderer.mode = "normal"
        self.network_connection = None
        self._set_music(self._game_music_path())
        self._initialize_level(level)
        if level in DEBUG_STAGE_LEVELS:
            self.bomb_count = 1
            self.freeze_count = 1
            self.undo_count = 3
            self.shift_count = 1
            self.punch_count = 1
            self.plant_count = 1

    def _force_debug_result(self, winner: int) -> None:
        if self.pause_menu_open:
            self._close_pause_menu()
        self.game_over = True
        self.winner = winner
        self.game_state = GameState.GAME_OVER
        self.active_skill = None
        self.win_cells = []
        self.is_win_sound_played = True
        self.is_lose_sound_played = True

    def _handle_debug_action(self, action: str | None) -> None:
        if action is None:
            return
        if action == "close":
            self.debug_panel = None
        elif action == "start":
            level = self.debug_panel.selected_level
            self.debug_panel = None
            self._close_pause_menu()
            self._start_debug_level(level)
        elif action == "win":
            self.debug_panel = None
            self._force_debug_result(BLACK_PLAYER)
        elif action == "loss":
            self.debug_panel = None
            self._force_debug_result(WHITE_PLAYER)
        elif action == "disable":
            self.debug_panel = None
            self.debug_mode = False
            self.renderer.debug_mode = False
            self._close_pause_menu()
            if hasattr(self, "debug_previous_skin"):
                self.renderer.select(self.debug_previous_skin)
                del self.debug_previous_skin
            self.game_state = GameState.MAIN_MENU
            self.game_mode = None
            if not self.renderer.old:
                ev_ui = getattr(self.renderer, "event_ui", None)
                if ev_ui is not None and hasattr(ev_ui, "reset_menu_intro"):
                    ev_ui.reset_menu_intro()

    def _check_blitz_timeout(self) -> bool:
        if self.game_mode == 'blitz' and self.game_state == GameState.PLAYER_TURN and not self.game_over:
            now = pygame.time.get_ticks()
            elapsed = now - self.blitz_turn_start
            self.blitz_remaining_ms = max(0, BLITZ_TIME_LIMIT - elapsed)
            if self.blitz_remaining_ms <= 0:
                # 超时判负
                print("⏰ 时间到！你超时了，AI 获胜！")
                self.game_over = True
                self.winner = WHITE_PLAYER
                self.game_state = GameState.GAME_OVER
                if not self.is_lose_sound_played:
                    self.renderer.play_sound("lose")
                    lose_sound_key = BOSS_LOSE_SOUNDS.get(self.current_level, "")
                    if lose_sound_key:
                        self.renderer.play_sound(lose_sound_key)
                    self.is_lose_sound_played = True
                return True
        return False

    def _process_game_events(self) -> None:
        for event in self.renderer.events():
            if event.type == pygame.QUIT:
                self.running = False
            elif self.debug_panel is not None:
                self._handle_debug_action(self.debug_panel.event(event))
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_mouse_click(event.pos)

    def _handle_keydown(self, event) -> None:
        if event.key == pygame.K_F7 and self.debug_mode and self.game_mode != "net":
            if not self.pause_menu_open:
                self._open_pause_menu()
            self.debug_panel = DebugPanel(self.current_level)
            return
        if event.key == pygame.K_ESCAPE:
            if self.pause_menu_open:
                self._close_pause_menu()
            else:
                self._open_pause_menu()
            return
        if self.pause_menu_open:
            return
        if event.key == pygame.K_SPACE and self.game_state == GameState.LEVEL_CLEAR and self.current_level :
            # 关卡通关 → 进入下一关
            self._advance_to_next_level()
        elif event.key == pygame.K_SPACE and self.game_state == GameState.ALL_CLEAR and self.current_level:
            # 全部通关 → 重新开始第一关
            self._restart_campaign_from_keyboard()
        elif event.key == pygame.K_SPACE and self.game_over and self.current_level:
            # 空格键重新开始（GAME_OVER 时重置到当前关）
            self._restart_level_from_keyboard()

    def _advance_to_next_level(self) -> None:
        self.is_win_sound_played = False  # 重置音效标志
        self.is_lose_sound_played = False  # 重置失败音效标志
        # 快棋模式：重置倒计时
        if self.game_mode == 'blitz':
            self.blitz_turn_start = pygame.time.get_ticks()
            self.blitz_remaining_ms = BLITZ_TIME_LIMIT
        if self.debug_mode and self.current_level in DEBUG_TEST_SEQUENCE:
            index = DEBUG_TEST_SEQUENCE.index(self.current_level)
            next_level = DEBUG_TEST_SEQUENCE[(index + 1) % len(DEBUG_TEST_SEQUENCE)]
            self._start_debug_level(next_level)
            return
        if self.current_level == LevelType.LEVEL_1_CHONGYUE:
            # 进入第二关：移位不继承，解锁破阵
            self.current_level = LevelType.LEVEL_2_NIAN
            self.board.reset()
            self.bomb_count = 0          # 炸弹暂不解锁
            self.freeze_count = 0        # 冰冻暂不解锁
            self.shift_count = 0         # 移位清零（不继承）
            self.punch_count = 1         # 解锁破阵
            self.plant_count = 0         # 播种暂不解锁
            self.undo_count = self.undo_count # 保留悔棋
            self.game_state = GameState.PLAYER_TURN
            self.current_player = BLACK_PLAYER
            self.game_over = False
            self.winner = EMPTY
            self.active_skill = None
            self.last_move_row = None
            self.last_move_col = None
            self.win_cells = []
            self.total_turns = 0
            print("\n" + "=" * 50)
            print("进入第二关 · 年！获得权能：武艺(破阵×1)")
            print(f"继承悔棋次数：{self.undo_count}")
            print("=" * 50)
        elif self.current_level == LevelType.LEVEL_2_NIAN:
            # 进入第三关：解锁炸弹
            self.current_level = LevelType.LEVEL_3_DUSK
            self.board.reset()
            self.bomb_count = 1          # 解锁炸弹
            self.freeze_count = 0        # 冰冻保持为0
            self.shift_count = 0         # 移位清零（不继承）
            self.punch_count = max(self.punch_count, 1)  # 保留破阵（至少1次）
            self.plant_count = 0         # 播种暂不解锁
            self.undo_count = self.undo_count # 保留悔棋
            self.game_state = GameState.PLAYER_TURN
            self.current_player = BLACK_PLAYER
            self.game_over = False
            self.winner = EMPTY
            self.active_skill = None
            self.last_move_row = None
            self.last_move_col = None
            self.win_cells = []
            self.total_turns = 0
            print("\n" + "=" * 50)
            print("进入第三关 · 夕！获得权能：熔铸(炸弹×1)")
            print(f"继承悔棋次数：{self.undo_count}，破阵次数：{self.punch_count}")
            print("=" * 50)
        elif self.current_level == LevelType.LEVEL_3_DUSK:
            # 进入第四关：解锁冰冻，悔棋+1
            self.current_level = LevelType.LEVEL_4_SHU
            self.board.reset()
            self.bomb_count = 1          # 保留炸弹
            self.freeze_count = 1        # 解锁冰冻
            self.shift_count = 0         # 移位清零（不继承）
            self.punch_count = max(self.punch_count, 1)  # 保留破阵（至少1次）
            self.plant_count = 0         # 播种暂不解锁
            self.undo_count += 1         # 奖励悔棋+1
            self.game_state = GameState.PLAYER_TURN
            self.current_player = BLACK_PLAYER
            self.game_over = False
            self.winner = EMPTY
            self.active_skill = None
            self.last_move_row = None
            self.last_move_col = None
            self.win_cells = []
            self.total_turns = 0
            print("\n" + "=" * 50)
            print("进入第四关 · 黍！获得权能：画影(冰冻×1)")
            print(f"当前炸弹：{self.bomb_count}，冰冻：{self.freeze_count}，悔棋：{self.undo_count}，破阵：{self.punch_count}")
            print("=" * 50)
        elif self.current_level == LevelType.LEVEL_4_SHU:
            # 进入第五关：解锁播种
            self.current_level = LevelType.LEVEL_5_WANG
            self.board.reset()
            self.bomb_count = 1          # 保留炸弹
            self.freeze_count = 1        # 保留冰冻
            self.shift_count = 0         # 移位清零（不继承）
            self.punch_count = max(self.punch_count, 1)  # 保留破阵（至少1次）
            self.plant_count = 1         # 解锁播种
            self.undo_count = self.undo_count # 保留悔棋
            self.game_state = GameState.PLAYER_TURN
            self.current_player = BLACK_PLAYER
            self.game_over = False
            self.winner = EMPTY
            self.active_skill = None
            self.last_move_row = None
            self.last_move_col = None
            self.win_cells = []
            self.total_turns = 0
            print("\n" + "=" * 50)
            print("进入第五关 · 望！获得权能：耕耘(耕耘×1)")
            print(f"当前炸弹：{self.bomb_count}，冰冻：{self.freeze_count}，悔棋：{self.undo_count}，破阵：{self.punch_count}，耕耘：{self.plant_count}")
            print("=" * 50)

    def _restart_campaign_from_keyboard(self) -> None:
        self.is_win_sound_played = False
        self.is_lose_sound_played = False
        self.current_level = LevelType.LEVEL_1_CHONGYUE
        self.board.reset()
        self.bomb_count = 0
        self.freeze_count = 0
        self.undo_count = 3
        self.shift_count = 3
        self.punch_count = 0
        self.plant_count = 0
        self.game_state = GameState.PLAYER_TURN
        self.current_player = BLACK_PLAYER
        self.game_over = False
        self.winner = EMPTY
        self.active_skill = None
        self.last_move_row = None
        self.last_move_col = None
        self.win_cells = []
        self.total_turns = 0
        print("\n" + "=" * 50)
        print("全部通关！重新开始第一关。")
        print("=" * 50)

    def _restart_level_from_keyboard(self) -> None:
        self.is_lose_sound_played = False  # 重置失败音效标志
        self.board.reset()
        # 快棋模式：重置倒计时
        if self.game_mode == 'blitz':
            self.blitz_turn_start = pygame.time.get_ticks()
            self.blitz_remaining_ms = BLITZ_TIME_LIMIT
        if self.current_level == LevelType.LEVEL_1_CHONGYUE:
            self.bomb_count = 0
            self.freeze_count = 0
            self.undo_count = 3
            self.shift_count = 3
            self.punch_count = 0
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_2_NIAN:
            self.bomb_count = 0
            self.freeze_count = 0
            self.undo_count = self.undo_count
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_3_DUSK:
            self.bomb_count = 1
            self.freeze_count = 0
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_4_SHU:
            self.bomb_count = 1
            self.freeze_count = 1
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_5_WANG:  # LEVEL_5_WANG
            self.bomb_count = 1
            self.freeze_count = 1
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 1
        elif self.current_level in DEBUG_STAGE_LEVELS:
            self.bomb_count = 1
            self.freeze_count = 1
            self.undo_count = 3
            self.shift_count = 1
            self.punch_count = 1
            self.plant_count = 1
        self.game_state = GameState.PLAYER_TURN
        self.current_player = BLACK_PLAYER
        self.game_over = False
        self.winner = EMPTY
        self.active_skill = None
        self.last_move_row = None
        self.last_move_col = None
        self.win_cells = []
        self.total_turns = 0
        print("\n" + "=" * 50)
        print("新一局开始！你是黑方，AI 是白方。")
        print("=" * 50)

    def _handle_mouse_click(self, window_pos) -> None:
        mouse_x, mouse_y = self.renderer.local_position(window_pos)
        if self.pause_menu_open:
            self._handle_pause_menu_action(
                self.renderer.get_pause_menu_action(mouse_x, mouse_y)
            )
            return
        if self.renderer.pause_hit(window_pos):
            self._open_pause_menu()
            return
        if self._handle_endgame_click():
            return

        clicked_skill = self.renderer.get_skill_from_pos(mouse_x, mouse_y)
        if clicked_skill is not None:
            self._handle_skill_button_click(clicked_skill)
            return

        if constants.IS_MY_TURN and self.active_skill is None:
            self._handle_board_click(mouse_x, mouse_y)
        elif constants.IS_MY_TURN and self.active_skill is not None:
            self._handle_skill_target_click(mouse_x, mouse_y)

    def _open_pause_menu(self) -> None:
        self.pause_menu_open = True
        self.pause_started_at = pygame.time.get_ticks()

    def _close_pause_menu(self) -> None:
        if self.game_mode == "blitz" and self.game_state == GameState.PLAYER_TURN:
            paused_duration = pygame.time.get_ticks() - self.pause_started_at
            self.blitz_turn_start += paused_duration
        self.pause_menu_open = False

    def _handle_pause_menu_action(self, action: str | None) -> None:
        if action == "resume":
            self._close_pause_menu()
        elif action in ("music_down", "music_up"):
            direction = -1 if action == "music_down" else 1
            self.music_volume = max(
                0.0,
                min(MAX_MUSIC_VOLUME, self.music_volume + direction * VOLUME_STEP),
            )
            self._apply_audio_levels()
        elif action in ("effects_down", "effects_up"):
            direction = -1 if action == "effects_down" else 1
            volume = round(max(0.0, min(1.0, self.sound_effect_volume + direction * VOLUME_STEP)), 2)
            if self._save_settings(replace(self.settings, effects=volume)):
                self.sound_effect_volume = volume
                self._apply_audio_levels()
        elif action == "skin_previous":
            self.renderer.cycle(-1)
        elif action == "skin_next":
            self.renderer.cycle(1)
        elif action == "main_menu":
            self._close_pause_menu()
            if self.network_connection is not None:
                self.network_connection.close()
                self.network_connection = None
            constants.IS_MY_TURN = True
            constants.IS_BLACK = True
            constants.IS_HOST = True
            self.game_state = GameState.MAIN_MENU
            self.game_mode = None
            if not self.renderer.old:
                ev_ui = getattr(self.renderer, "event_ui", None)
                if ev_ui is not None and hasattr(ev_ui, "reset_menu_intro"):
                    ev_ui.reset_menu_intro()
        elif action == "exit":
            self.pause_menu_open = False
            self.running = False

    def _handle_endgame_click(self) -> bool:
        if self.game_state == GameState.LEVEL_CLEAR:
            return True
        if self.game_state == GameState.ALL_CLEAR and self.current_level:
            self.is_win_sound_played = False
            self.is_lose_sound_played = False
            self.current_level = LevelType.LEVEL_1_CHONGYUE
            self.board.reset()
            self.bomb_count = 0
            self.freeze_count = 0
            self.undo_count = 3
            self.shift_count = 3
            self.punch_count = 0
            self.plant_count = 0
            self.game_state = GameState.PLAYER_TURN
            self.current_player = BLACK_PLAYER
            self.game_over = False
            self.winner = EMPTY
            self.active_skill = None
            self.last_move_row = None
            self.last_move_col = None
            self.win_cells = []
            self.total_turns = 0
            print("\n" + "=" * 50)
            print("全部通关！重新开始第一关。")
            print("=" * 50)
            if self.game_mode == 'blitz':
                self.blitz_turn_start = pygame.time.get_ticks()
                self.blitz_remaining_ms = BLITZ_TIME_LIMIT
            return True
        if self.game_over and self.current_level:
            self.is_lose_sound_played = False  # 重置失败音效标志
            self.board.reset()
            if self.current_level == LevelType.LEVEL_1_CHONGYUE:
                self.bomb_count = 0
                self.freeze_count = 0
                self.undo_count = 3
                self.shift_count = 3
                self.punch_count = 0
                self.plant_count = 0
            elif self.current_level == LevelType.LEVEL_2_NIAN:
                self.bomb_count = 0
                self.freeze_count = 0
                self.shift_count = 0
                self.punch_count = 1
                self.plant_count = 0
            elif self.current_level == LevelType.LEVEL_3_DUSK:
                self.bomb_count = 1
                self.freeze_count = 0
                self.shift_count = 0
                self.punch_count = 1
                self.plant_count = 0
            elif self.current_level == LevelType.LEVEL_4_SHU:
                self.bomb_count = 1
                self.freeze_count = 1
                self.shift_count = 0
                self.punch_count = 1
                self.plant_count = 0
            else:  # LEVEL_5_WANG
                self.bomb_count = 1
                self.freeze_count = 1
                self.shift_count = 0
                self.punch_count = 1
                self.plant_count = 1
            self.game_state = GameState.PLAYER_TURN
            self.current_player = BLACK_PLAYER
            self.game_over = False
            self.winner = EMPTY
            self.active_skill = None
            self.last_move_row = None
            self.last_move_col = None
            self.win_cells = []
            self.total_turns = 0
            print("\n" + "=" * 50)
            print("新一局开始！你是黑方，AI 是白方。")
            print("=" * 50)
            if self.game_mode == 'blitz':
                self.blitz_turn_start = pygame.time.get_ticks()
                self.blitz_remaining_ms = BLITZ_TIME_LIMIT
            return True
        return False

    def _handle_skill_button_click(self, clicked_skill: SkillType) -> None:
        if not constants.IS_MY_TURN:
            return

        if clicked_skill == SkillType.BOMB:
            if self.bomb_count > 0:
                # 选中炸弹技能，等待点击棋盘
                self.game_state = GameState.SKILL_SELECT
                self.active_skill = SkillType.BOMB
                print("💣 已选择炸弹技能，请点击棋盘目标位置")
            else:
                print("炸弹次数已用完！")

        elif clicked_skill == SkillType.FREEZE:
            if self.freeze_count > 0:
                # 选中冰冻技能，等待点击棋盘
                self.game_state = GameState.SKILL_SELECT
                self.active_skill = SkillType.FREEZE
                print("❄ 已选择冰冻技能，请点击棋盘目标位置")
            else:
                print("冰冻次数已用完！")

        elif clicked_skill == SkillType.UNDO:
            if self.undo_count > 0:
                # 悔棋：立即执行，不需要点棋盘
                undone_ai_move = self.board.undo()  # 撤销 AI 的最后一步
                if undone_ai_move is not None:
                    self.undo_count -= 1
                    print(f"↩ 悔棋成功！撤销了 AI 的落子 ({undone_ai_move[0]}, {undone_ai_move[1]})")

                    # 再撤销玩家自己的最后一步
                    undone_player_move = self.board.undo()
                    if undone_player_move is not None:
                        print(f"   同时撤销了玩家的落子 ({undone_player_move[0]}, {undone_player_move[1]})")

                    # 更新最后一手棋坐标
                    if self.board.history:
                        self.last_move_row, self.last_move_col, _ = self.board.history[-1]
                    else:
                        self.last_move_row, self.last_move_col = None, None

                    # 回合回到玩家
                    self.game_state = GameState.PLAYER_TURN
                    self.current_player = BLACK_PLAYER
                    self.active_skill = None
                    print(f"   悔棋剩余次数：{self.undo_count}")
                    if self.game_mode == 'blitz':
                        self.blitz_turn_start = pygame.time.get_ticks()
                        self.blitz_remaining_ms = BLITZ_TIME_LIMIT

                    # 音效
                    self.renderer.play_sound("undo")
                else:
                    print("没有棋子可以悔棋！")
            else:
                print("悔棋次数已用完！")

        elif clicked_skill == SkillType.SHIFT:
            # 移位技能：仅第一关重岳可用，立即生效（无差别：黑白皆可）
            if self.shift_count > 0 and self.current_level == LevelType.LEVEL_1_CHONGYUE:
                # 收集所有已有棋子（黑子+白子）和所有空地
                all_pieces = []
                empty_cells = []
                for r in range(BOARD_SIZE):
                    for c in range(BOARD_SIZE):
                        if self.board.grid[r][c] in (BLACK_PLAYER, WHITE_PLAYER):
                            all_pieces.append((r, c, self.board.grid[r][c]))
                        elif self.board.grid[r][c] == EMPTY and not self.board.frozen[r][c]:
                            empty_cells.append((r, c))

                if all_pieces and empty_cells:
                    source_row, source_col, piece_color = random.choice(all_pieces)
                    target_row, target_col = random.choice(empty_cells)

                    # 执行移位：源变空，目标变该棋子原色
                    self.board.grid[source_row][source_col] = EMPTY
                    self.board.grid[target_row][target_col] = piece_color

                    # 更新历史记录
                    self.board.history = [
                        history_entry for history_entry in self.board.history
                        if not (history_entry[0] == source_row and history_entry[1] == source_col)
                    ]
                    self.board.history.append((target_row, target_col, piece_color))

                    self.shift_count -= 1
                    color_name = "黑子" if piece_color == BLACK_PLAYER else "白子"
                    print(f"⇄ 移位成功！{color_name} ({source_row},{source_col}) → ({target_row},{target_col})，剩余次数：{self.shift_count}")
                    self.renderer.play_sound("place")
                else:
                    print("没有可移动的棋子或空地！")
            else:
                print("移位次数已用完或不在第一关！")

        elif clicked_skill == SkillType.PUNCH:
            if self.punch_count > 0:
                # 选中破阵技能，等待点击棋盘
                self.game_state = GameState.SKILL_SELECT
                self.active_skill = SkillType.PUNCH
                print("👊 已选择破阵技能，请点击棋盘目标位置（将清除整列棋子）")
            else:
                print("破阵次数已用完！")

        elif clicked_skill == SkillType.PLANT:
            if self.plant_count > 0:
                # 选中耕耘技能，等待点击棋盘空地
                self.game_state = GameState.SKILL_SELECT
                self.active_skill = SkillType.PLANT
                print("🌱 已选择耕耘技能，请点击棋盘空地种下种子")
            else:
                print("耕耘次数已用完！")

    def _handle_board_click(self, mouse_x: int, mouse_y: int) -> None:
        cell = self.renderer.get_cell_from_pos(mouse_x, mouse_y)
        if cell is not None:
            row, col = cell
            if constants.IS_BLACK and self.game_mode=='net':
                self.current_player = BLACK_PLAYER
            elif not constants.IS_BLACK and self.game_mode=='net':
                self.current_player = WHITE_PLAYER

            if self.board.place(row, col, self.current_player):
                print(f"玩家落子：({row}, {col})")
                self.last_move_row, self.last_move_col = row, col
                self.total_turns += 1  # 回合计数+1
                # 落子音效
                self.renderer.play_sound("place")
                if self.game_mode=='net':
                    if self.network_connection is not None and self.network_connection._conn is not None:
                        self.network_connection.send({
                            "type": "move",
                            "row": row,
                            "col": col,
                        })

                # 检查玩家是否获胜
                win_flag, self.win_cells = self.board.check_win(row, col, self.current_player)
                if win_flag:
                    print("🎉 游戏结束！")
                    self.winner = self.current_player
                    if self.game_mode == 'pvp' or self.game_mode == 'net':
                        # PvP模式：一方获胜 → 游戏结束
                        self.game_over = True
                        self.game_state = GameState.GAME_OVER
                    else:
                        # 第五关通关 → ALL_CLEAR，其他关 → LEVEL_CLEAR
                        if self.current_level == LevelType.LEVEL_5_WANG:
                            self.game_state = GameState.ALL_CLEAR
                        else:
                            self.game_state = GameState.LEVEL_CLEAR

                    if self.game_mode =='net':
                        self.network_connection.send({
                            "type": "win"
                        })
                    if not self.is_win_sound_played:
                        self.renderer.play_sound("level_clear")
                        # 播放 Boss 专属获胜语音
                        win_sound_key = BOSS_WIN_SOUNDS.get(self.current_level, "")
                        if win_sound_key:
                            self.renderer.play_sound(win_sound_key)
                        self.is_win_sound_played = True
                else:
                    if self.game_mode == 'pvp':
                        # PvP模式：直接切换到另一方回合（两人交替鼠标操作）
                        self.game_state = GameState.PLAYER_TURN
                        if self.current_player == BLACK_PLAYER:
                            self.current_player = WHITE_PLAYER
                        else:
                            self.current_player = BLACK_PLAYER
                    elif self.game_mode == 'net':
                        constants.IS_MY_TURN = False
                        #客机在回合结束时执行枯萎逻辑，主机在回合开始时执行，确保两边枯萎结果统一
                        if not constants.IS_HOST:
                            self.board.wither_seeds()
                        self.current_player=constants.IS_BLACK
                    else:
                        # 切换到 AI 回合
                        self.game_state = GameState.AI_TURN
                        self.current_player = WHITE_PLAYER
                        constants.IS_MY_TURN = False
                    # 快棋模式：重置倒计时
                    if self.game_mode == 'blitz':
                        self.blitz_turn_start = pygame.time.get_ticks()
                        self.blitz_remaining_ms = BLITZ_TIME_LIMIT

    def _handle_skill_target_click(self, mouse_x: int, mouse_y: int) -> None:
        cell = self.renderer.get_cell_from_pos(mouse_x, mouse_y)
        if cell is not None:
            row, col = cell

            if self.active_skill == SkillType.BOMB:
                # 执行炸弹
                removed = self.board.bomb(row, col)
                self.bomb_count -= 1
                print(f"💣 炸弹引爆！({row}, {col}) 及其周围，清除了 {len(removed)} 个棋子")
                # 炸弹音效
                self.renderer.play_sound("bomb")

                # 炸弹后清除最后落子标记（棋盘已被破坏）
                self.last_move_row, self.last_move_col = None, None

                # 切换回合
                constants.IS_MY_TURN = False
                self.active_skill = None
                self.game_state = GameState.AI_TURN
                if self.game_mode == 'blitz':
                    self.blitz_turn_start = pygame.time.get_ticks()
                    self.blitz_remaining_ms = BLITZ_TIME_LIMIT
                #发送技能信息
                if self.game_mode=="net":
                    self.network_connection.send({
                        "type":"skill",
                        "row": row,
                        "col": col,
                        "name":"BOMB"
                    })
                    if not constants.IS_HOST:
                        self.board.wither_seeds()

            elif self.active_skill == SkillType.FREEZE:
                # 执行冰冻
                if self.board.freeze_cell(row, col):
                    self.freeze_count -= 1
                    print(f"❄ 冰冻成功！位置 ({row}, {col}) 已标记为不可落子")
                    # 冰冻音效
                    self.renderer.play_sound("freeze")
                else:
                    print(f"❄ 冰冻失败！位置 ({row}, {col}) 已有棋子或已被冰冻")

                # 切换回合
                constants.IS_MY_TURN = False
                self.active_skill = None
                self.game_state = GameState.AI_TURN
                if self.game_mode == 'blitz':
                    self.blitz_turn_start = pygame.time.get_ticks()
                    self.blitz_remaining_ms = BLITZ_TIME_LIMIT
                # 发送技能信息
                if self.game_mode == "net":
                    self.network_connection.send({
                        "type": "skill",
                        "row": row,
                        "col": col,
                        "name": "FREEZE"
                    })
                    if not constants.IS_HOST:
                        self.board.wither_seeds()

            elif self.active_skill == SkillType.PUNCH:
                # 破阵：消除选中格所在整列的所有棋子（黑白皆可，种子也可清除）
                removed = []
                for r in range(BOARD_SIZE):
                    if self.board.grid[r][col] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                        removed.append((r, col, self.board.grid[r][col]))
                        self.board.grid[r][col] = EMPTY
                        self.board.seed_timers.pop((r, col), None)
                if removed:
                    removed_positions = {(r, c) for r, c, _ in removed}
                    self.board.history = [history_entry for history_entry in self.board.history if (history_entry[0], history_entry[1]) not in removed_positions]
                self.punch_count -= 1
                print(f"👊 破阵！清除了第 {col} 列 {len(removed)} 个棋子/种子，剩余次数：{self.punch_count}")
                self.renderer.play_sound("punch")

                # 清除最后落子标记（棋盘已被破坏）
                self.last_move_row, self.last_move_col = None, None

                # 切换回合
                constants.IS_MY_TURN = False
                self.active_skill = None
                self.game_state = GameState.AI_TURN
                if self.game_mode == 'blitz':
                    self.blitz_turn_start = pygame.time.get_ticks()
                    self.blitz_remaining_ms = BLITZ_TIME_LIMIT
                # 发送技能信息
                if self.game_mode == "net":
                    self.network_connection.send({
                        "type": "skill",
                        "row": row,
                        "col": col,
                        "name": "PUNCH"
                    })
                    if not constants.IS_HOST:
                        self.board.wither_seeds()

            elif self.active_skill == SkillType.PLANT:
                # 耕耘：在空地种下一颗种子(SEED=3)
                if self.board.plant_seed(row, col):
                    self.plant_count -= 1
                    print(f"🌱 耕耘成功！位置 ({row}, {col}) 已种下种子（寿命10回合），剩余次数：{self.plant_count}")
                    self.renderer.play_sound("plant")
                else:
                    print(f"🌱 耕耘失败！位置 ({row}, {col}) 不是空地")

                # 切换回合
                constants.IS_MY_TURN = False
                self.active_skill = None
                self.game_state = GameState.AI_TURN
                if self.game_mode == 'blitz':
                    self.blitz_turn_start = pygame.time.get_ticks()
                    self.blitz_remaining_ms = BLITZ_TIME_LIMIT
                # 发送技能信息
                if self.game_mode == "net":
                    self.network_connection.send({
                        "type": "skill",
                        "row": row,
                        "col": col,
                        "name": "PLANT"
                    })
                    if not constants.IS_HOST:
                        self.board.wither_seeds()


    def _process_network_messages(self) -> None:
        if self.network_connection is not None:
            while not self.network_connection.msg_queue.empty():
                network_message = self.network_connection.msg_queue.get()  # 从队列取出一条消息

                # 根据消息类型执行对应逻辑
                if network_message["type"] == "move":
                    # 对方落子：更新本地棋盘
                    row, col = network_message["row"], network_message["col"]
                    if not constants.IS_BLACK and self.game_mode == 'net':
                        self.current_player = BLACK_PLAYER
                    elif  constants.IS_BLACK and self.game_mode == 'net':
                        self.current_player = WHITE_PLAYER
                    self.board.place(row, col,self.current_player)
                    self.last_move_row,self.last_move_col = row, col
                    # 切换到己方回合
                    constants.IS_MY_TURN = True
                    if constants.IS_HOST:
                        # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                        #蔓延结果发送暂时使用耕种技能的消息发送，游戏内表现完全一致仅控制台输出有歧义
                        _synchronize_host_seed_state(self.board, self.network_connection)
                elif network_message["type"]=="win":
                    print("🤣 游戏结束！你输了")

                    # PvP模式：一方获胜 → 游戏结束
                    self.game_over = True
                    self.game_state = GameState.GAME_OVER

                    # 第五关通关 → ALL_CLEAR，其他关 → LEVEL_CLEAR
                    if self.current_level == LevelType.LEVEL_5_WANG:
                        self.game_state = GameState.ALL_CLEAR
                    else:
                        self.game_state = GameState.LEVEL_CLEAR

                    if not self.is_win_sound_played:
                        self.renderer.play_sound("level_clear")
                        # 播放 Boss 专属获胜语音
                        win_sound_key = BOSS_WIN_SOUNDS.get(self.current_level, "")
                        if win_sound_key:
                            self.renderer.play_sound(win_sound_key)
                        self.is_win_sound_played = True
                elif network_message["type"]=="skill":
                    print(f"敌人技能！{network_message["name"]}")
                    row,col=network_message["row"],network_message["col"]
                    if network_message["name"]== "BOMB":
                        # 执行炸弹
                        removed = self.board.bomb(row, col)
                        print(f"💣 炸弹引爆！({row}, {col}) 及其周围，清除了 {len(removed)} 个棋子")
                        # 炸弹音效
                        self.renderer.play_sound("bomb")

                        # 炸弹后清除最后落子标记（棋盘已被破坏）
                        self.last_move_row, self.last_move_col = None, None
                        # 切换回合
                        constants.IS_MY_TURN = True
                        self.active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            _synchronize_host_seed_state(self.board, self.network_connection)



                    elif network_message["name"] == "FREEZE":
                        # 执行冰冻
                        if self.board.freeze_cell(row, col):
                            print(f"❄ 冰冻成功！位置 ({row}, {col}) 已标记为不可落子")
                            # 冰冻音效
                            self.renderer.play_sound("freeze")
                        else:
                            print(f"❄ 冰冻失败！位置 ({row}, {col}) 已有棋子或已被冰冻")
                         # 切换回合
                        constants.IS_MY_TURN = True
                        self.active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            _synchronize_host_seed_state(self.board, self.network_connection)


                    elif network_message["name"] == "PUNCH":
                        # 破阵：消除选中格所在整列的所有棋子（黑白皆可，种子也可清除）
                        removed = []
                        for r in range(BOARD_SIZE):
                            if self.board.grid[r][col] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                                removed.append((r, col, self.board.grid[r][col]))
                                self.board.grid[r][col] = EMPTY
                                self.board.seed_timers.pop((r, col), None)
                        if removed:
                            removed_positions = {(r, c) for r, c, _ in removed}
                            self.board.history = [history_entry for history_entry in self.board.history if (history_entry[0], history_entry[1]) not in removed_positions]
                        print(f"👊 破阵！清除了第 {col} 列 {len(removed)} 个棋子/种子，剩余次数：{self.punch_count}")
                        self.renderer.play_sound("punch")

                        # 清除最后落子标记（棋盘已被破坏）
                        self.last_move_row, self.last_move_col = None, None
                        # 切换回合
                        constants.IS_MY_TURN = True
                        self.active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            _synchronize_host_seed_state(self.board, self.network_connection)


                    elif network_message["name"] == "PLANT":
                        # 耕耘：在空地种下一颗种子(SEED=3)
                        if self.board.plant_seed(row, col):
                            print(f"🌱 耕耘成功！位置 ({row}, {col}) 已种下种子（寿命10回合），剩余次数：{self.plant_count}")
                            self.renderer.play_sound("plant")
                        else:
                            print(f"🌱 耕耘失败！位置 ({row}, {col}) 不是空地")
                        # 切换回合
                        constants.IS_MY_TURN = True
                        self.active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            _synchronize_host_seed_state(self.board, self.network_connection)


    def _process_ai_turn(self) -> None:
        if not self.game_over and self.game_state == GameState.AI_TURN and not (self.game_mode=='pvp'or self.game_mode=='net'):
            # ★ 体验优化：先刷新屏幕让玩家看到自己的棋子
            self.renderer.draw_board(self.current_level)
            self.renderer.draw_frozen(self.board.frozen)
            self.renderer.draw_all_pieces(self.board.grid)
            if self.last_move_row is not None:
                self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)
            self.renderer.draw_sidebar(self.game_state, self.current_player,
                                  self.bomb_count, self.freeze_count, self.undo_count,
                                  self.active_skill, self.current_level, self.game_over, self.winner,
                                  self.shift_count, self.punch_count, self.plant_count)
            self.renderer.present()

            # ★ 模拟 AI 思考延迟（600ms），增强真实感 + 错开音效
            pygame.time.delay(700)

            # AI 计算最佳落子
            ai_row, ai_col = self.ai.get_best_move()

            if self.board.place(ai_row, ai_col, WHITE_PLAYER):
                print(f"AI(白方) 落子：({ai_row}, {ai_col})")
                self.last_move_row, self.last_move_col = ai_row, ai_col
                self.total_turns += 1  # 回合计数+1
                # AI 落子音效
                self.renderer.play_sound("place")
                constants.IS_MY_TURN = True
                # 快棋模式：重置倒计时
                if self.game_mode == 'blitz':
                    self.blitz_turn_start = pygame.time.get_ticks()
                    self.blitz_remaining_ms = BLITZ_TIME_LIMIT

                # 检查 AI 是否获胜
                win_flag, self.win_cells = self.board.check_win(ai_row, ai_col, WHITE_PLAYER)
                if win_flag:
                    print("😞 AI(白方)获胜！")
                    self.game_over = True
                    self.winner = WHITE_PLAYER
                    self.game_state = GameState.GAME_OVER
                    if not self.is_lose_sound_played:
                        self.renderer.play_sound("lose")
                        # 播放 Boss 专属失败语音
                        lose_sound_key = BOSS_LOSE_SOUNDS.get(self.current_level, "")
                        if lose_sound_key:
                            self.renderer.play_sound(lose_sound_key)
                        self.is_lose_sound_played = True
                else:
                    self._apply_ai_turn_environment()


    def _apply_ai_turn_environment(self) -> None:
        if self.current_level == LevelType.LEVEL_1_CHONGYUE:
            self._apply_chongyue_environment()
        elif self.current_level == LevelType.LEVEL_2_NIAN:
            self._apply_nian_environment()
        elif self.current_level == LevelType.LEVEL_3_DUSK:
            self._apply_dusk_environment()
        elif self.current_level == LevelType.LEVEL_4_SHU:
            self._apply_shu_environment()
        elif self.current_level == LevelType.LEVEL_5_WANG:
            self._apply_wang_environment()
        self._finish_ai_turn()

    def _apply_chongyue_environment(self) -> None:
        if self.current_level == LevelType.LEVEL_1_CHONGYUE and self.total_turns % 3 == 0:
            try:
                # 随机选择行或列（0=行, 1=列）
                if random.choice([0, 1]) == 0:
                    target_row = random.randint(0, BOARD_SIZE - 1)
                    target_col = -1
                    removed_count = 0
                    for c in range(BOARD_SIZE):
                        if self.board.grid[target_row][c] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                            self.board.grid[target_row][c] = EMPTY
                            self.board.seed_timers.pop((target_row, c), None)
                            removed_count += 1
                    direction_name = f"第 {target_row} 行"
                else:
                    target_row = -1
                    target_col = random.randint(0, BOARD_SIZE - 1)
                    removed_count = 0
                    for r in range(BOARD_SIZE):
                        if self.board.grid[r][target_col] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                            self.board.grid[r][target_col] = EMPTY
                            self.board.seed_timers.pop((r, target_col), None)
                            removed_count += 1
                    direction_name = f"第 {target_col} 列"

                if removed_count > 0:
                    # 清理历史中被震碎的棋子
                    if target_row >= 0:
                        removed_positions = {(target_row, c) for c in range(BOARD_SIZE)}
                    else:
                        removed_positions = {(r, target_col) for r in range(BOARD_SIZE)}
                    self.board.history = [history_entry for history_entry in self.board.history if (history_entry[0], history_entry[1]) not in removed_positions]
                    self.last_move_row, self.last_move_col = None, None

                    print(f"👊 重岳震碎了{direction_name}！清除了 {removed_count} 个棋子/种子")

                    # ---- 视觉反馈 ----
                    self.renderer.play_sound("punch")

                    self.renderer.draw_board(self.current_level)
                    self.renderer.draw_frozen(self.board.frozen)
                    self.renderer.draw_all_pieces(self.board.grid)
                    if self.last_move_row is not None:
                        self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)
                    self.renderer.draw_sidebar(self.game_state, self.current_player,
                                          self.bomb_count, self.freeze_count, self.undo_count,
                                          self.active_skill, self.current_level, self.game_over, self.winner,
                                          self.shift_count, self.punch_count, self.plant_count)

                    # 红色高亮矩形覆盖整行或整列
                    if target_row >= 0:
                        flash_overlay = pygame.Surface((BOARD_PX + CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                        flash_overlay.fill((255, 50, 50, 160))
                        flash_x = MARGIN - CELL_SIZE // 2
                        flash_y = MARGIN + target_row * CELL_SIZE - CELL_SIZE // 2
                        self.renderer.draw_board_flash(flash_overlay, (flash_x, flash_y))
                    else:
                        flash_overlay = pygame.Surface((CELL_SIZE, BOARD_PX + CELL_SIZE), pygame.SRCALPHA)
                        flash_overlay.fill((255, 50, 50, 160))
                        flash_x = MARGIN + target_col * CELL_SIZE - CELL_SIZE // 2
                        flash_y = MARGIN - CELL_SIZE // 2
                        self.renderer.draw_board_flash(flash_overlay, (flash_x, flash_y))

                    self.renderer.draw_environment_announcement(
                        "重岳震碎了阵型！", (255, 80, 80)
                    )

                    self.renderer.present()
                    pygame.time.delay(800)
            except Exception as error:
                print(f"[重岳天灾] 异常被捕获，防止循环中断：{error}")

    def _apply_nian_environment(self) -> None:
        if self.current_level == LevelType.LEVEL_2_NIAN and self.total_turns % 6 == 0:
            # 找出所有空坐标
            empty_cells = []
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    if self.board.grid[r][c] == EMPTY:
                        empty_cells.append((r, c))
            if empty_cells:
                disaster_row, disaster_col = random.choice(empty_cells)
                try:
                    self.board.bomb(disaster_row, disaster_col)
                    print(f"⚡ 天灾降临！位置 ({disaster_row}, {disaster_col}) 及其周围棋子被清除")
                    self.last_move_row, self.last_move_col = None, None

                    # ---- 天灾视觉反馈 ----
                    self.renderer.play_sound("bomb")

                    # 绘制当前棋盘作为底图
                    self.renderer.draw_board(self.current_level)
                    self.renderer.draw_frozen(self.board.frozen)
                    self.renderer.draw_all_pieces(self.board.grid)
                    if self.last_move_row is not None:
                        self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)
                    self.renderer.draw_sidebar(self.game_state, self.current_player,
                                          self.bomb_count, self.freeze_count, self.undo_count,
                                          self.active_skill, self.current_level, self.game_over, self.winner,
                                          self.shift_count, self.punch_count, self.plant_count)

                    # 红色半透明遮罩覆盖 3x3 轰炸范围
                    disaster_overlay = pygame.Surface((CELL_SIZE * 3, CELL_SIZE * 3), pygame.SRCALPHA)
                    disaster_overlay.fill((255, 50, 50, 160))  # 半透明红
                    overlay_x = MARGIN + (disaster_col - 1) * CELL_SIZE
                    overlay_y = MARGIN + (disaster_row - 1) * CELL_SIZE
                    self.renderer.draw_board_flash(disaster_overlay, (overlay_x, overlay_y))

                    self.renderer.draw_environment_announcement(
                        "年降下了天灾！", (255, 60, 60)
                    )

                    self.renderer.present()
                    pygame.time.delay(800)
                except Exception:
                    pass  # 避免异常导致整个循环崩溃

    def _apply_dusk_environment(self) -> None:
        if self.current_level == LevelType.LEVEL_3_DUSK and self.total_turns % 4 == 0:
            empty_cells = []
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    if self.board.grid[r][c] == EMPTY and not self.board.frozen[r][c]:
                        empty_cells.append((r, c))
            if empty_cells:
                freeze_row, freeze_col = random.choice(empty_cells)
                if self.board.freeze_cell(freeze_row, freeze_col):
                    print(f"❄ 墨汁冰冻！位置 ({freeze_row}, {freeze_col}) 已被冻结")

                    # ---- 冰冻视觉反馈 ----
                    self.renderer.play_sound("freeze")

                    self.renderer.draw_board(self.current_level)
                    self.renderer.draw_frozen(self.board.frozen)
                    self.renderer.draw_all_pieces(self.board.grid)
                    if self.last_move_row is not None:
                        self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)
                    self.renderer.draw_sidebar(self.game_state, self.current_player,
                                          self.bomb_count, self.freeze_count, self.undo_count,
                                          self.active_skill, self.current_level, self.game_over, self.winner,
                                          self.shift_count, self.punch_count, self.plant_count)

                    # 浅蓝色闪烁高亮覆盖被冻结的格子
                    frozen_x, frozen_y = self.renderer.get_pixel_from_cell(freeze_row, freeze_col)
                    half = CELL_SIZE // 2
                    flash_overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    flash_overlay.fill((100, 180, 255, 180))  # 浅蓝半透明
                    self.renderer.screen.blit(flash_overlay, (frozen_x - half, frozen_y - half))

                    self.renderer.draw_environment_announcement(
                        "夕冻结了棋盘！", (120, 200, 255)
                    )

                    self.renderer.present()
                    pygame.time.delay(800)

    def _apply_shu_environment(self) -> None:
        if self.current_level == LevelType.LEVEL_4_SHU :
            # 每4回合播撒一颗种子
            if self.total_turns % 4 == 0:
                empty_cells = self.board.get_empty_cells()
                if empty_cells:
                    seed_row, seed_col = random.choice(empty_cells)
                    if self.board.plant_seed(seed_row, seed_col):
                        print(f"🌱 黍耕耘播撒了生机！位置 ({seed_row}, {seed_col})（寿命4回合）")

                        # ---- 耕耘视觉反馈 ----
                        self.renderer.play_sound("plant")

                        self.renderer.draw_board(self.current_level)
                        self.renderer.draw_frozen(self.board.frozen)
                        self.renderer.draw_all_pieces(self.board.grid)
                        if self.last_move_row is not None:
                            self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)
                        self.renderer.draw_sidebar(self.game_state, self.current_player,
                                              self.bomb_count, self.freeze_count, self.undo_count,
                                              self.active_skill, self.current_level, self.game_over, self.winner,
                                              self.shift_count, self.punch_count, self.plant_count)

                        # 绿色半透明高亮覆盖播种格
                        seed_x, seed_y = self.renderer.get_pixel_from_cell(seed_row, seed_col)
                        half = CELL_SIZE // 2
                        seed_flash = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                        seed_flash.fill((80, 220, 80, 180))  # 绿色半透明
                        self.renderer.screen.blit(seed_flash, (seed_x - half, seed_y - half))

                        self.renderer.draw_environment_announcement(
                            "黍耕耘播撒了生机！", (120, 240, 80)
                        )

                        self.renderer.present()
                        pygame.time.delay(800)

    def _apply_wang_environment(self) -> None:
        if self.current_level == LevelType.LEVEL_5_WANG:
            newly_spread_seeds = self.board.spread_seeds()
            if newly_spread_seeds:
                print(f"🌿 种子蔓延！新增 {len(newly_spread_seeds)} 颗种子（寿命4回合）：{newly_spread_seeds}")

        # ---- 第五关专属机制：望的【天道抹除】（无差别，每5回合触发） ----
        if self.current_level == LevelType.LEVEL_5_WANG and self.total_turns % 5 == 0:
            # 扫描所有已有棋子（黑子+白子，无差别）
            all_pieces = []
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    if self.board.grid[r][c] in (BLACK_PLAYER, WHITE_PLAYER):
                        all_pieces.append((r, c))

            if all_pieces:
                # 随机抽取最多3颗棋子抹除
                pieces_to_remove = min(4, len(all_pieces))
                removed_cells = random.sample(all_pieces, pieces_to_remove)

                for removed_row, removed_col in removed_cells:
                    self.board.grid[removed_row][removed_col] = EMPTY
                    self.board.seed_timers.pop((removed_row, removed_col), None)

                # 从历史中移除被抹除的棋子
                removed_positions = set(removed_cells)
                self.board.history = [history_entry for history_entry in self.board.history
                                 if (history_entry[0], history_entry[1]) not in removed_positions]

                print(f"👁️ 望施展天道抹除！抹除了 {pieces_to_remove} 颗棋子：{removed_cells}")
                self.renderer.play_sound("capture")

                # ---- 视觉反馈 ----
                self.renderer.draw_board(self.current_level)
                self.renderer.draw_frozen(self.board.frozen)
                self.renderer.draw_all_pieces(self.board.grid)
                if self.last_move_row is not None:
                    self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)
                self.renderer.draw_sidebar(self.game_state, self.current_player,
                                      self.bomb_count, self.freeze_count, self.undo_count,
                                      self.active_skill, self.current_level, self.game_over, self.winner,
                                      self.shift_count, self.punch_count, self.plant_count)

                # 在被抹除的格子上闪烁红色高亮
                for removed_row, removed_col in removed_cells:
                    removed_x, removed_y = self.renderer.get_pixel_from_cell(removed_row, removed_col)
                    half = CELL_SIZE // 2
                    red_flash = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    red_flash.fill((255, 50, 50, 180))  # 半透明红
                    self.renderer.screen.blit(red_flash, (removed_x - half, removed_y - half))

                self.renderer.draw_environment_announcement(
                    "望抹除了棋盘上的棋子！", (255, 80, 80)
                )

                self.renderer.present()
                pygame.time.delay(800)

                # 更新最后一手棋标记
                if self.board.history:
                    self.last_move_row, self.last_move_col, _ = self.board.history[-1]
                else:
                    self.last_move_row, self.last_move_col = None, None

    def _finish_ai_turn(self) -> None:
        self.game_state = GameState.PLAYER_TURN
        self.current_player = BLACK_PLAYER
        # 种子蔓延 + 枯萎衰老（AI回合结束时执行
        newly_spread_seeds = self.board.spread_seeds()
        self.board.wither_seeds()
        if newly_spread_seeds:
            print(f"🌿 种子蔓延！新增 {len(newly_spread_seeds)} 颗种子：{newly_spread_seeds}")

    def _draw_frame(self) -> None:





        # ================================================
        # 绘制
        # ================================================
        self.renderer.draw_board(self.current_level)           # 棋盘网格 + 背景图 + 面板背景
        self.renderer.draw_frozen(self.board.frozen)          # 冰冻标记（半透明蓝块）
        self.renderer.draw_all_pieces(self.board.grid)        # 所有棋子
        if self.game_mode=="blitz" and not self.game_over and self.game_state==GameState.PLAYER_TURN:
            self.renderer.draw_timer(self.blitz_remaining_ms)
        elif self.game_mode=="blitz" and not self.game_over and self.game_state==GameState.AI_TURN:
            self.renderer.draw_timer(4999)

        # 关卡通关/游戏结束：绘制获胜连线高亮
        if (self.game_state in (GameState.LEVEL_CLEAR, GameState.ALL_CLEAR) or self.game_over) and self.win_cells:
            self.renderer.draw_win_highlight(self.win_cells)
        # 非结束状态：最后一手棋高亮标记
        elif self.last_move_row is not None:
            self.renderer.draw_last_move_highlight(self.last_move_row, self.last_move_col)

        # 侧边栏（Boss立绘、关卡名、技能按钮、状态信息）
        self.renderer.draw_sidebar(self.game_state, self.current_player,
                              self.bomb_count, self.freeze_count, self.undo_count,
                              self.active_skill, self.current_level, self.game_over, self.winner,
                              self.shift_count, self.punch_count, self.plant_count)

        # ---- 技能释放范围随动瞄准提示 ----
        if self.game_state == GameState.SKILL_SELECT and self.active_skill is not None:
            self.renderer.draw_skill_target_preview(self.active_skill, self.board.grid)

        # 关卡通关弹窗
        if self.game_state == GameState.LEVEL_CLEAR:
            self.renderer.draw_level_clear_overlay(self.current_level)
        elif self.game_state == GameState.ALL_CLEAR:
            self.renderer.draw_level_clear_overlay(self.current_level, all_clear=True)
        # 游戏结束弹窗
        elif self.game_over:
            self.renderer.draw_game_over_overlay(self.winner, self.current_level)

        if self.pause_menu_open:
            self.renderer.draw_pause_menu(self.music_volume, self.sound_effect_volume)
        if self.debug_panel is not None:
            self.debug_panel.draw(self.renderer.ui)

        # 刷新屏幕
        self.renderer.present()
        self.clock.tick(60)

    # 12. 退出
    # 停止 BGM


    def _initialize_level(self, first_level: LevelType = LevelType.LEVEL_1_CHONGYUE):
        """Reset the board and skill counts for a campaign level."""

        self.current_level = first_level
        self.board.reset()
        self.game_state = GameState.PLAYER_TURN
        self.current_player = BLACK_PLAYER
        self.game_over = False
        self.winner = EMPTY
        self.active_skill = None
        self.last_move_row = None
        self.last_move_col = None
        self.win_cells = []
        self.total_turns = 0
        self.is_win_sound_played = False
        self.is_lose_sound_played = False
        self.blitz_turn_start = pygame.time.get_ticks()
        self.blitz_remaining_ms = BLITZ_TIME_LIMIT

        if self.current_level == LevelType.LEVEL_1_CHONGYUE:
            self.bomb_count = 0
            self.freeze_count = 0
            self.undo_count = 3
            self.shift_count = 3
            self.punch_count = 0
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_2_NIAN:
            self.bomb_count = 0
            self.freeze_count = 0
            self.undo_count = 3
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_3_DUSK:
            self.bomb_count = 1
            self.freeze_count = 0
            self.undo_count = 3
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 0
        elif self.current_level == LevelType.LEVEL_4_SHU:
            self.bomb_count = 1
            self.freeze_count = 1
            self.undo_count = 4
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 0
        else:  # LEVEL_5_WANG
            self.bomb_count = 1
            self.freeze_count = 1
            self.undo_count = 4
            self.shift_count = 0
            self.punch_count = 1
            self.plant_count = 1

    def _initialize_network_game(self):
        """Reset the board and skill counts before connecting to a peer."""

        self.current_level = LevelType.LEVEL_1_CHONGYUE
        self.board.reset()
        self.game_state = GameState.PLAYER_TURN
        self.current_player = BLACK_PLAYER
        self.game_over = False
        self.winner = EMPTY
        self.active_skill = None
        self.last_move_row = None
        self.last_move_col = None
        self.win_cells = []
        self.total_turns = 0
        self.is_win_sound_played = False
        self.is_lose_sound_played = False
        self.bomb_count = 1
        self.freeze_count =1
        self.punch_count = 1
        self.plant_count = 1
        self.undo_count  = 0
        self.shift_count = 0
        peer_port=PORT
        peer_ip=self._request_peer_address()
        if not self.running:
            return
        if peer_ip and peer_ip.strip():
            peer_ip = peer_ip.strip()
            if ":" in peer_ip:
                peer_address, peer_port = peer_ip.split(":")
                peer_ip = peer_address
                peer_port = int(peer_port)
            else:
                peer_address=peer_ip
                peer_port=PORT
            constants.IS_HOST=False
            constants.IS_BLACK=False
            constants.IS_MY_TURN=False
            print("作为客机")
            self.network_connection=TCPSocket(peer_address,peer_port)

        else:
            constants.IS_HOST=True
            constants.IS_BLACK=True
            constants.IS_MY_TURN=True
            print("作为主机")
            self.network_connection=TCPSocket()
    def _request_peer_address(self, title="输入", prompt="请输入对方IP") -> str | None:
        if not self.renderer.old:
            value, quit_requested = self.renderer.request_peer_address(prompt)
            if quit_requested:
                self.running = False
            return value
        root = Tk()
        root.withdraw()  # 隐藏主窗口，只弹出输入框
        try:
            return simpledialog.askstring(title, prompt)
        finally:
            root.destroy()

    def run(self) -> None:
        """
        游戏主入口：
        - 初始化 pygame 窗口
        - 创建 Board、GameRenderer、AIPlayer 实例
        - 状态机驱动主循环：玩家落子 → AI 响应 + 技能系统
        """
        # 1. 初始化 pygame
        pygame.init()

        # 1.5 初始化音频 mixer
        try:
            pygame.mixer.init()
        except pygame.error:
            print("[音频] mixer 初始化失败，将静默运行")

        # 2. 创建窗口
        viewport = WindowViewport()
        self.screen = viewport.canvas
        pygame.display.set_caption(f"{GAME_TITLE} - 技能五子棋")

        # 3. 创建棋盘、渲染器、AI 实例
        self.board = Board()
        self.renderer = GameView(self.screen, viewport)
        self.ai = AIPlayer(self.board)
        self.settings_file = settings_path()
        self.settings = Settings.load(self.settings_file)
        self.renderer.select(self.settings.skin)
        self.settings_editor = None
        self.music_volume = MUSIC_VOLUME
        self.sound_effect_volume = self.settings.effects
        self._apply_audio_levels()

        # 4. 游戏状态变量
        self.game_state = GameState.MAIN_MENU     # 状态机（启动时显示主菜单）
        self.game_mode = None                      # 'normal', 'blitz', 'pvp'
        self.debug_mode = False
        self.debug_panel = None
        self.current_player = BLACK_PLAYER        # 黑方先行（玩家）
    #不用GameState的GameOver而是创建一个独立的game_over，疑似冗余
        self.game_over = False
        self.winner = EMPTY
        self.current_level = LevelType.LEVEL_1_CHONGYUE  # 当前关卡（默认第一关重岳）
        self.network_connection: Optional[TCPSocket]=None


        # 5. 技能系统变量 - 第一关重岳：3次悔棋，3次移位，0炸弹，0冰冻，0破阵，0播种
        self.bomb_count = 0
        self.freeze_count = 0
        self.undo_count = 3
        self.shift_count = 3       # 第一关重岳专属：移位次数
        self.punch_count = 0       # 破阵次数（第二关起解锁）
        self.plant_count = 0       # 播种次数（第五关起解锁）
        self.active_skill = None   # 当前选中的技能

        # 6. 最后一手棋坐标（用于高亮标记）
        self.last_move_row = None
        self.last_move_col = None

        # 7. 获胜棋子坐标列表（用于游戏结束时的连线高亮）
        self.win_cells = []

        # 8. 环境系统：总回合计数器
        self.total_turns = 0

        # 9. 音效防重复播放标志位（防止 while 循环截断重播）
        self.is_win_sound_played = False   # 过关胜利音效
        self.is_lose_sound_played = False  # 失败音效

        # 10. 快棋模式倒计时：记录玩家回合开始的 tick
        self.blitz_turn_start = 0
        self.blitz_remaining_ms = BLITZ_TIME_LIMIT
        self.pause_menu_open = False
        self.pause_started_at = 0
        self._set_music(self.renderer.menu_music_path or self._game_music_path())

    #为什么主函数要自己写初始化状态而不是用该函数直接初始化？




        # 11. 主循环
        self.clock = pygame.time.Clock()
        self.running = True

        while self.running:
            if self._process_main_menu_frame():
                continue
            if self.pause_menu_open:
                self._process_game_events()
                self._draw_frame()
                continue
            if self._check_blitz_timeout():
                continue
            self._process_game_events()
            if self.pause_menu_open:
                self._draw_frame()
                continue
            self._process_network_messages()
            self._process_ai_turn()
            self._draw_frame()

        # 12. 退出
        # 停止 BGM
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        pygame.quit()
        sys.exit()


def main() -> None:
    GameApplication().run()

