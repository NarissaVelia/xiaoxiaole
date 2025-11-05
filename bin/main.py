import sys
import pygame
from pygame.locals import *
from core.first_eye import Screen_Manager
from core.handler import Manager
from core.sort_score import Score_Manager

def main():
    pygame.init()
    pygame.font.SysFont("SimHei", 24)  # 确保中文显示

    # 创建游戏窗口（根据实际分辨率调整）
    screen = pygame.display.set_mode((900, 600))
    pygame.display.set_caption("消消乐")

    # 实例化管理对象
    mr = Screen_Manager()
    mg = Manager()
    ms = Score_Manager()

    # 传递屏幕对象
    mg.screen = screen
    mr.screen = screen
    ms.screen = screen

    while True:
        # 1. 绘制底层界面（游戏主界面/结束界面）
        if mr.status == 0:
            mr.open_game_init()
        elif mg.status == 1:
            mg.reset_animal()
            AnimalSpriteGroup = mg.start_game_init()
            mg.clear_ele()
            mg.is_death_map()
            mg.exchange_ele(AnimalSpriteGroup)
        elif mg.status == 2 and not mg.need_resurrect and not mg.is_resurrecting:
            if not mg.has_resurrected:
                mg.check_score_range()
            mg.record_score()
            ms.choice_game_init()

        # 2. 绘制复活相关界面（覆盖在底层之上）
        mg.stop_game()  # 检查游戏结束条件
        mg.judge_time()  # 更新时间

        # 3. 关键：如果正在观看广告，绘制半透明黑色层和倒计时（覆盖在最上层）
        if mg.is_resurrecting:
            # 先绘制半透明黑色层覆盖原有页面
            overlay = pygame.Surface((screen.get_width(), screen.get_height()), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))  # 透明度180（0-255）
            screen.blit(overlay, (0, 0))
            # 再绘制广告文字和倒计时
            mg.draw_ad_countdown()  # 仅绘制文字和数字，不重复绘制背景
        elif mg.need_resurrect and mg.status == 2:
            mg.draw_resurrect_window()

        pygame.display.flip()

        # 事件处理
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            if event.type == KEYDOWN:
                if event.key == K_q or event.key == K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            # 页面事件分发
            if mr.status == 0:
                mr.mouse_select(event)
            elif mg.status in (1, 2):
                mg.mouse_select(event)
                if mg.need_resurrect or mg.is_resurrecting:
                    mg.handle_resurrect_event(event)
            if ms.status == 2:
                ms.mouse_select(event)

            # 广告倒计时事件
            if mg.is_resurrecting and event.type == pygame.USEREVENT + 1:
                mg.handle_ad_event(event)

if __name__ == "__main__":
    main()