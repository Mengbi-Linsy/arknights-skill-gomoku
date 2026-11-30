"""Keep presentation and pointer bounds consistent when the SDL window resizes."""

import pygame

from ui_themes import WINDOW_SIZE


class WindowViewport:
    def __init__(self):
        pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
        self.canvas = pygame.Surface(WINDOW_SIZE).convert()
        self._scaled = None

    def _rect(self):
        window = pygame.display.get_surface()
        return self.canvas.get_rect().fit(window.get_rect())

    def position(self, point):
        rect = self._rect()
        if not rect.width or not rect.height:
            return -1, -1
        return ((point[0] - rect.x) * self.canvas.get_width() // rect.width,
                (point[1] - rect.y) * self.canvas.get_height() // rect.height)

    def pointer(self):
        return self.position(pygame.mouse.get_pos())

    def events(self):
        for event in pygame.event.get():
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                position = self.position(event.pos)
                if event.type == pygame.MOUSEBUTTONDOWN and not self.canvas.get_rect().collidepoint(position):
                    continue
                event = pygame.event.Event(event.type, event.dict | {"pos": position})
            yield event

    def native_rect(self, logical):
        fitted = self._rect()
        scale = fitted.width / self.canvas.get_width()
        return pygame.Rect(fitted.x + round(logical.x * scale),
                           fitted.y + round(logical.y * scale),
                           round(logical.width * scale), round(logical.height * scale))

    def present(self):
        window = pygame.display.get_surface()
        fitted = self._rect()
        if not fitted.width or not fitted.height:
            return
        if fitted.size == self.canvas.get_size():
            image = self.canvas
        else:
            if self._scaled is None or self._scaled.get_size() != fitted.size:
                self._scaled = pygame.Surface(fitted.size).convert(self.canvas)
            image = pygame.transform.smoothscale(self.canvas, fitted.size, self._scaled)
        if fitted != window.get_rect():
            window.fill("#13171e")
        window.blit(image, fitted)
        pygame.display.flip()
