import sys
import pygame
from core.base import Base
from core.entity import Font_Fact, Element
from core.handler import Manager


class Score_Manager(Base):
    """
    游戏排行榜界面的管理
    """

    def __init__(self, manager_instance=None):
        super(Score_Manager, self).__init__()
        self.manager = manager_instance  # 存储Manager实例引用

    def choice_game_init(self):
        """ 游戏排行榜界面的初始化 """
        if self.status == 2:
            # 背景的 绘制
            Element(Element.bg_choice_image, (0, 0)).draw(self.screen)
            # 游戏分数的绘制
            li = sorted(Manager.score_list, reverse=True)
            for k, item in enumerate(li[:8]):
                Font_Fact(str(item) + "  Score", \
                          (Element.score_order_rect[0] + 50, \
                           Element.score_order_rect[1] + \
                           k * 50), 35, (0, 0, 0)).draw(self.screen)
            pygame.display.flip()

    def mouse_select(self, event):
        """ 游戏排行榜界面的事件监听 """
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_x, mouse_y = event.pos
            if self.status == 2:
                # "再来一次" 的鼠标监听
                if Font_Fact.again_game_posi[0] < mouse_x < \
                        Font_Fact.again_game_posi[0] + 200 and \
                        Font_Fact.again_game_posi[1] < mouse_y < \
                        Font_Fact.again_game_posi[1] + 60:
                    # 游戏进入打怪状态
                    Base.status = 1

                    # 重置游戏状态（使用现有实例，重新开始倒计时）
                    if self.manager:
                        self.manager.reset_game()  # 调用Manager实例的reset_game方法

                # "退出游戏" 的鼠标监听
                elif Font_Fact.quit_game_posi[0] < mouse_x < \
                        Font_Fact.quit_game_posi[0] + 200 and \
                        Font_Fact.quit_game_posi[1] < mouse_y < \
                        Font_Fact.quit_game_posi[1] + 60:
                    sys.exit()

            if event.type == pygame.MOUSEBUTTONUP:
                pass
