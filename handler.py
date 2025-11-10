import pygame
from pygame.locals import *
import time
import random
from functools import lru_cache  # 缓存相关
from .base import Base
from .entity import Element, Font_Fact
from .achievement import AchievementManager


class Manager(Base):
    """
    游戏进行中的管理
    """
    stop_width = 63  # 正方形 退出 按钮 的 边长
    reset_layout = True  # 重新 布局元素的标志
    cur_sel = [-1, -1]  # 当前选中的 小方块, 值为 矩阵 索引
    score = 0  # 游戏得分
    # 消除水果列表：消除各小水果的个数
    destory_animal_num = [0, 0, 0, 0, 0, 0]
    # 计分规则列表:  消除每一类水果所得的分数
    every_animal_score = [1, 2, 1, 1, 2, 1]
    last_sel = [-1, -1]  # 上一次选中的水果, 值为水果索引
    exchange_status = -1  # 交换的 标志， 1: 代表交换 ， -1: 不交换
    score_list = []  # 排行榜存储分数列表
    death_sign = True  # 死图标志，初始不是死图

    TIMEOUT = 1000 * 60 * 1.5  # 每场游戏的规定时长
    start_time = 0  # 每场游戏的开始时间
    end_time = 0  # 每场游戏的时间
    running_time = 0  # 每场游戏的运行时间, 毫秒
    time_is_over = False  # 每场游戏的时间状态控制

    def __init__(self):
        super(Manager, self).__init__()
        # 水果矩阵： 存储每个小方块中所要绘制的水果的编号(0 - 5),
        # -1 代表不画， -2 代表将要消除
        self.animal = [[-1 for i in range(self._width)] for j in range(self._height)]
        # 道具系统 - 新增道具相关属性
        self.hammer_selected = False  # 锤子道具选中标志
        # 成就系统
        self.achievement_manager = AchievementManager(self.screen)
        self.achievement_button_rect = pygame.Rect(600, 560, 80, 30)  # 成就按钮位置
        # 连击系统
        self.max_combo = 0  # 最大连击数
        self.current_combo = 0  # 当前连击数
        # 音频系统初始化
        pygame.mixer.init()
        pygame.mixer.set_num_channels(8)  # 设置足够的音频通道

        # 背景音乐使用通道0
        try:
            self.background_music = pygame.mixer.Sound("static/voice/90s背景音.MP3")
            self.music_playing = False
        except Exception as e:
            print(f"背景音乐加载失败: {e}")
            self.background_music = None
            self.music_playing = False

    def start_game_init(self):
        """ 游戏 页面 绘制  """
        # 重置成就统计数据（每局游戏重新开始）
        self.reset_achievement_stats()

        # 绘制 打怪 的 背景
        Element(Element.bg_start_image, (0, 0)).draw(self.screen)
        # 绘制 暂停键
        Element(Element.stop, Element.stop_position).draw(self.screen)
        # 绘制 显示 分数的 板子
        score_board = Element(Element.board_score, Element.score_posi)
        score_board.draw(self.screen)
        # 播放背景音乐（使用通道0）
        if not self.music_playing and self.background_music:
            # 使用通道0播放背景音乐，循环播放
            pygame.mixer.Channel(0).play(self.background_music, loops=-1)
            self.music_playing = True
        # 绘制 游戏分数
        str_score = str(self.score)
        for k, sing in enumerate(str_score):
            Element(Element.score[int(sing)], (755 + k * 32, 40)).draw(self.screen)
        # 创建 小方块背景图片 精灵 组
        BrickSpriteGroup = pygame.sprite.Group()
        # 创建 水果 精灵 组
        AnimalSpriteGroup = pygame.sprite.Group()
        # 向精灵组中 添加 精灵
        for row in range(self._height):
            for col in range(self._width):
                x, y = self.cell_xy(row, col)
                BrickSpriteGroup.add(Element(Element.brick, (x, y)))
                if self.animal[row][col] != -2:
                    AnimalSpriteGroup.add(Element(Element.animal[self.animal[row][col]], (x, y)))
        # 绘制 小方块 的 背景 图
        BrickSpriteGroup.draw(self.screen)
        # 绘制 小方块 中 的 水果
        for ani in AnimalSpriteGroup:
            self.screen.blit(ani.image, ani.rect)
        # 绘制 鼠标所点击的 水果的 突出显示边框
        if self.cur_sel != [-1, -1]:
            frame_sprite = Element(Element.frame_image, self.cell_xy(self.cur_sel[0], self.cur_sel[1]))
            self.screen.blit(frame_sprite.image, frame_sprite.rect)
        # 绘制道具按钮
        self.draw_tools()
        # 绘制成就按钮
        self.draw_achievement_button()
        # 绘制游戏倒计时时间
        if not self.time_is_over:
            if self.running_time <= self.TIMEOUT:
                try:
                    time_str = \
                    time.strftime("%X", time.localtime(self.TIMEOUT // 1000 - self.running_time // 1000)).partition(
                        ":")[2]
                    Font_Fact(time_str, Font_Fact.show_time_posi, 43, (0, 0, 0)).draw(self.screen)
                except Exception as e:
                    pass
        else:
            time_str = "00:00"
            Font_Fact(time_str, Font_Fact.show_time_posi, 43, (0, 0, 0)).draw(self.screen)

        pygame.display.flip()  # 更新页面显示， 必须添加

        return AnimalSpriteGroup

    def clear_ele(self):
        """ 清除 标记 元素 ， 且 上方元素 向下 坠落  """
        single_score = self.score
        self.change_value_sign = False
        # 停止背景音乐
        single_score = self.score
        self.change_value_sign = False
        for i in range(self._height):
            for j in range(self._width):
                if self.exist_right(i, j, 5):
                    self.change_value_sign = True
                    if self.exist_down(i, j + 2, 3):
                        # 记录 消除 的 水果 数量
                        self.destory_animal_num[self.animal[i][j]] += 7
                        # 对矩阵中消除的水果位置标记清除为 -2 , 代表将被消除
                        self.change_right(i, j, 5)
                        self.change_down(i, j + 2, 3)
                    else:
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_right(i, j, 5)
                elif self.exist_right(i, j, 4):
                    self.change_value_sign = True
                    if self.exist_down(i, j + 1, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_right(i, j, 4)
                        self.change_down(i, j + 1, 3)
                    elif self.exist_down(i, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_right(i, j, 4)
                        self.change_down(i, j, 3)
                    else:
                        self.destory_animal_num[self.animal[i][j]] += 4
                        self.change_right(i, j, 4)
                elif self.exist_right(i, j, 3):
                    self.change_value_sign = True
                    if self.exist_down(i, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_right(i, j, 3)
                        self.change_down(i, j, 3)
                    elif self.exist_down(i, j + 1, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_right(i, j, 3)
                        self.change_down(i, j + 1, 3)
                    elif self.exist_down(i, j + 2, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_right(i, j, 3)
                        self.change_down(i, j + 2, 3)
                    else:
                        self.destory_animal_num[self.animal[i][j]] += 3
                        self.change_right(i, j, 3)
                elif self.exist_down(i, j, 5):
                    self.change_value_sign = True
                    if self.exist_right(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 7
                        self.change_down(i, j, 5)
                        self.change_right(i + 2, j, 3)
                    elif self.exist_left(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 7
                        self.change_down(i, j, 5)
                        self.change_left(i + 2, j, 3)
                    else:
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_down(i, j, 5)
                elif self.exist_down(i, j, 4):
                    self.change_value_sign = True
                    if self.exist_right(i + 1, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_down(i, j, 4)
                        self.change_right(i + 1, j, 3)
                    elif self.exist_left(i + 1, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_down(i, j, 4)
                        self.change_left(i + 1, j, 3)
                    elif self.exist_right(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_down(i, j, 4)
                        self.change_right(i + 2, j, 3)
                    elif self.exist_left(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_down(i, j, 4)
                        self.change_left(i + 2, j, 3)
                    else:
                        self.destory_animal_num[self.animal[i][j]] += 4
                        self.change_down(i, j, 4)
                elif self.exist_down(i, j, 3):
                    self.change_value_sign = True
                    if self.exist_right(i + 1, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_down(i, j, 3)
                        self.change_right(i + 1, j, 3)
                    elif self.exist_left(i + 1, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_down(i, j, 3)
                        self.change_left(i + 1, j, 3)
                    elif self.exist_right(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_down(i, j, 3)
                        self.change_right(i + 2, j, 3)
                    elif self.exist_left(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_down(i, j, 3)
                        self.change_left(i + 2, j, 3)
                    elif self.exist_left(i + 2, j, 2) and self.exist_right(i + 2, j, 2):
                        self.destory_animal_num[self.animal[i][j]] += 5
                        self.change_down(i, j, 3)
                        self.change_left(i + 2, j, 2)
                        self.change_right(i + 2, j, 2)
                    elif self.exist_left(i + 2, j, 2) and self.exist_right(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_down(i, j, 3)
                        self.change_left(i + 2, j, 2)
                        self.change_right(i + 2, j, 3)
                    elif self.exist_left(i + 2, j, 3) and self.exist_right(i + 2, j, 2):
                        self.destory_animal_num[self.animal[i][j]] += 6
                        self.change_down(i, j, 3)
                        self.change_left(i + 2, j, 3)
                        self.change_right(i + 2, j, 2)
                    elif self.exist_left(i + 2, j, 3) and self.exist_right(i + 2, j, 3):
                        self.destory_animal_num[self.animal[i][j]] += 7
                        self.change_down(i, j, 3)
                        self.change_left(i + 2, j, 3)
                        self.change_right(i + 2, j, 3)
                    else:
                        self.destory_animal_num[self.animal[i][j]] += 3
                        self.change_down(i, j, 3)

        self.drop_animal()  # 下降函数

        self.cal_score(self.destory_animal_num)  # 计算分数

        # 根据此次交换 获得的分数 绘制 不同的 鼓励的 语句
        single_score = self.score - single_score

        # 更新连击数
        if single_score > 0:
            self.current_combo += 1
            if self.current_combo > self.max_combo:
                self.max_combo = self.current_combo

            # 检查单次消除分数成就
            if single_score >= 10:
                self.achievement_manager.update_stat("single_elimination_score", value=single_score)
        else:
            # 没有消除，重置连击
            self.current_combo = 0

        from core.entity import PlaySound
        sound_player = PlaySound()
        if single_score < 5:
            pass
        elif single_score < 8:  # 绘制 Good
            Element(Element.single_score[0], (350, 250)).draw(self.screen)
            sound_player.play_good()  # 这会使用通道1播放，不会影响背景音乐
            pygame.display.flip()
            pygame.time.delay(500)
        elif single_score < 10:  # 绘制 Great
            Element(Element.single_score[1], (350, 250)).draw(self.screen)
            sound_player.play_great()  # 使用通道1播放
            pygame.display.flip()
            pygame.time.delay(500)
        elif single_score < 15:  # 绘制 Amazing
            Element(Element.single_score[2], (350, 250)).draw(self.screen)
            sound_player.play_amazing()  # 使用通道1播放
            pygame.display.flip()
            pygame.time.delay(500)
        elif single_score < 20:  # 绘制 Excellent
            Element(Element.single_score[3], (350, 250)).draw(self.screen)
            sound_player.play_excellent()  # 使用通道1播放
            pygame.display.flip()
            pygame.time.delay(500)
        elif single_score >= 20:  # 绘制 Unbelievable
            Element(Element.single_score[4], (350, 250)).draw(self.screen)
            sound_player.play_unbelievable()  # 使用通道1播放
            pygame.display.flip()
            pygame.time.delay(500)

        return self.change_value_sign

    def drop_animal(self):
        """ 水果掉落函数  """
        clock = pygame.time.Clock()

        position = []  # 水果矩阵中要消除的水果列表
        for i in range(self._width):
            for j in range(self._height):
                if self.animal[i][j] == -2:
                    x, y = self.cell_xy(i, j)
                    position.append((x, y))
        # 绘制 消除小方块的 消除效果
        if position != []:
            for index in range(0, 9):
                # clock.tick(40)
                for pos in position:
                    Element(Element.brick, pos).draw(self.screen)
                    Element(Element.bling[index], (pos[0], pos[1])).draw(self.screen)
                    pygame.display.flip()

        for i in range(self._width):
            # 此行之上所有要降落的水果的背景图片列表
            brick_position = []
            # 此行之上所有要降落的水果列表
            fall_animal_list = []
            speed = [0, 1]
            for j in range(self._height):
                if self.animal[i][j] == -2:
                    x, y = self.cell_xy(i, j)
                    brick_position.append((x, y))
                    for m in range(i, -1, -1):
                        if m == 0:  # 此列中最上方的水果(补缺)
                            self.animal[m][j] = random.randint(0, 5)
                        else:
                            x, y = self.cell_xy(m - 1, j)
                            brick_position.append((x, y))
                            animal = Element(Element.animal[self.animal[m - 1][j]], (x, y))
                            fall_animal_list.append(animal)
                            # 在水果矩阵列表中交换上下两个水果。
                            self.animal[m][j] = self.animal[m - 1][j]
            # 移动所消除的小方块的上方的小方块向下移动
            while speed != [0, 0] and fall_animal_list != []:
                # 绘制水果的背景图片
                for position in brick_position:
                    Element(Element.brick, position).draw(self.screen)
                # 向下移动水果
                for animal_sprite in fall_animal_list:
                    animal_sprite.move(speed)
                    animal_sprite.draw(self.screen)
                    speed = animal_sprite.speed
                pygame.display.flip()

    def exchange_ele(self, AnimalSpriteGroup):
        """  交换 鼠标 前后 点击的 两个 元素  """
        # 在函数开头先初始化 last_sprite
        last_sprite = None
        if self.exchange_status == -1:
            self.last_sel = self.cur_sel
        if self.exchange_status == 1:
            last_x, last_y = self.cell_xy(*self.last_sel)
            cur_x, cur_y = self.cell_xy(*self.cur_sel)
            # 左右 相邻
            if self.last_sel[0] == self.cur_sel[0]:  # 比较的是矩阵索引
                for animal_sur in AnimalSpriteGroup:
                    if animal_sur.rect.topleft == (last_x, last_y):
                        last_sprite = animal_sur
                        last_sprite.speed = [self.cur_sel[1] - \
                                             self.last_sel[1], 0]
                    if animal_sur.rect.topleft == (cur_x, cur_y):
                        cur_sprite = animal_sur
                        cur_sprite.speed = [self.last_sel[1] - \
                                            self.cur_sel[1], 0]
            # 上下 相邻
            elif self.last_sel[1] == self.cur_sel[1]:
                for animal_sur in AnimalSpriteGroup:
                    if animal_sur.rect.topleft == (last_x, last_y):
                        last_sprite = animal_sur
                        last_sprite.speed = [0, self.cur_sel[0] - \
                                             self.last_sel[0]]
                    if animal_sur.rect.topleft == (cur_x, cur_y):
                        cur_sprite = animal_sur
                        cur_sprite.speed = [0, self.last_sel[0] - \
                                            self.cur_sel[0]]
            # 移动水果
            if last_sprite is not None:
                while last_sprite.speed != [0, 0]:
                    pygame.time.delay(5)
                    Element(Element.brick, (last_x, last_y)).draw(self.screen)
                    Element(Element.brick, (cur_x, cur_y)).draw(self.screen)
                    last_sprite.move(last_sprite.speed)
                    cur_sprite.move(cur_sprite.speed)
                    last_sprite.draw(self.screen)
                    cur_sprite.draw(self.screen)
                    pygame.display.flip()
                    pass
            else:
                # 处理 last_sprite 为 None 的情况
                print("No sprite selected for exchange")
                return

            self.change_value()  # 交换 水果 值
            if not self.clear_ele():  # 交换 后 若 不存在消除， 则 归位
                self.change_value()
            self.exchange_status = -1  # 关闭交换
            self.cur_sel = [-1, -1]  # 保证 每次 交换的 两个元素 不 存在交叉

    def change_value(self):
        """ 交换水果 """
        temp = self.animal[self.last_sel[0]][self.last_sel[1]]
        self.animal[self.last_sel[0]][self.last_sel[1]] \
            = self.animal[self.cur_sel[0]][self.cur_sel[1]]
        self.animal[self.cur_sel[0]][self.cur_sel[1]] = temp

    def draw_tools(self):
        """绘制道具按钮（带缩放功能）"""
        import os

        # 绘制炸弹道具
        if os.path.exists(Element.bomb_image):
            # 加载图片并缩放
            bomb_img = pygame.image.load(Element.bomb_image)
            bomb_img = pygame.transform.scale(bomb_img, (Element.tool_width, Element.tool_height))
            self.screen.blit(bomb_img, Element.bomb_posi)

        # 绘制刷新道具
        if os.path.exists(Element.refresh_image):
            refresh_img = pygame.image.load(Element.refresh_image)
            refresh_img = pygame.transform.scale(refresh_img, (Element.tool_width, Element.tool_height))
            self.screen.blit(refresh_img, Element.refresh_posi)

        # 绘制锤子道具
        if os.path.exists(Element.hammer_image):
            hammer_img = pygame.image.load(Element.hammer_image)
            hammer_img = pygame.transform.scale(hammer_img, (Element.tool_width, Element.tool_height))
            self.screen.blit(hammer_img, Element.hammer_posi)

    def use_hammer(self, row, col):
        """锤子道具：消除选中的水果"""
        if self.animal[row][col] != -1:  # 只消除有水果的位置
            # 记录消除的水果类型并计算分数
            fruit_type = self.animal[row][col]
            self.destory_animal_num[fruit_type] += 1  # 增加消除计数
            self.animal[row][col] = -2  # 标记为消除
        self.clear_ele()  # 触发消除逻辑

    def use_bomb(self, row, col):
        """炸弹道具：消除周围3x3水果"""
        for i in range(row - 1, row + 2):
            for j in range(col - 1, col + 2):
                if 0 <= i < self._height and 0 <= j < self._width:
                    if self.animal[i][j] != -1:  # 只消除有水果的位置
                        # 记录消除的水果类型并计算分数
                        fruit_type = self.animal[i][j]
                        self.destory_animal_num[fruit_type] += 1  # 增加消除计数
                        self.animal[i][j] = -2  # 标记为消除
        self.clear_ele()  # 触发消除逻辑

    def draw_achievement_button(self):
        """绘制成就按钮"""
        # 绘制成就按钮背景
        pygame.draw.rect(self.screen, (70, 130, 180), self.achievement_button_rect)
        # 绘制按钮文字
        font = pygame.font.Font("static/font/zhengqingke.ttf", 16)
        text = font.render("成就", True, (255, 255, 255))
        text_rect = text.get_rect(center=self.achievement_button_rect.center)
        self.screen.blit(text, text_rect)

        # 显示成就进度
        unlocked, total = self.achievement_manager.get_achievement_progress()
        progress_text = font.render(f"{unlocked}/{total}", True, (255, 215, 0))
        progress_rect = progress_text.get_rect(center=(self.achievement_button_rect.centerx,
                                                       self.achievement_button_rect.centery + 20))
        self.screen.blit(progress_text, progress_rect)

    def use_refresh(self):
        """刷新道具：重新排列所有水果"""
        for i in range(self._height):
            for j in range(self._width):
                self.animal[i][j] = random.randint(0, 5)

    def use_hammer(self, row, col):
        """锤子道具：消除选中的水果"""
        if self.animal[row][col] != -1:  # 只消除有水果的位置
            # 记录消除的水果类型并计算分数
            fruit_type = self.animal[row][col]
            self.destory_animal_num[fruit_type] += 1  # 增加消除计数
            self.animal[row][col] = -2  # 标记为消除
        self.clear_ele()  # 触发消除逻辑

    def check_tool_click(self, mouse_x, mouse_y):
        """检查是否点击了道具按钮"""
        # 检查炸弹按钮
        if Element.bomb_posi[0] <= mouse_x <= Element.bomb_posi[0] + Element.tool_width and \
                Element.bomb_posi[1] <= mouse_y <= Element.bomb_posi[1] + Element.tool_height:
            return "bomb"
        # 检查刷新按钮
        elif Element.refresh_posi[0] <= mouse_x <= Element.refresh_posi[0] + Element.tool_width and \
                Element.refresh_posi[1] <= mouse_y <= Element.refresh_posi[1] + Element.tool_height:
            return "refresh"
        # 检查锤子按钮
        elif Element.hammer_posi[0] <= mouse_x <= Element.hammer_posi[0] + Element.tool_width and \
                Element.hammer_posi[1] <= mouse_y <= Element.hammer_posi[1] + Element.tool_height:
            return "hammer"
        return None

    def mouse_select(self, event):
        """  游戏 页面 事件监听  """
        if event.type == MOUSEBUTTONDOWN:  # 鼠标按下事件
            mouse_x, mouse_y = event.pos  # 获取当前鼠标的坐标
            if self.status == 1:
                # 先检查是否点击了道具按钮（优先级最高）
                tool_clicked = self.check_tool_click(mouse_x, mouse_y)
                if tool_clicked:
                    if tool_clicked == "bomb" and self.cur_sel != [-1, -1]:
                        self.use_bomb(self.cur_sel[0], self.cur_sel[1])
                    elif tool_clicked == "refresh":
                        self.use_refresh()
                    elif tool_clicked == "hammer":
                        # 如果当前有选中的水果，立即使用锤子消除
                        if self.cur_sel != [-1, -1]:
                            self.use_hammer(self.cur_sel[0], self.cur_sel[1])
                        else:
                            # 如果没有选中的水果，设置锤子选中状态
                            self.hammer_selected = True
                    # 道具使用后重置选择状态
                    self.cur_sel = [-1, -1]
                    self.last_sel = [-1, -1]
                    return  # 道具点击后直接返回，不处理其他点击

                # 再检查是否点击了退出按钮
                elif Element.stop_position[0] < mouse_x < \
                        Element.stop_position[0] + Manager.stop_width \
                        and Element.stop_position[1] < mouse_y < \
                        Element.stop_position[1] + Manager.stop_width:
                    # 记录当前游戏得分
                    self.record_score()
                    # 不可为  self.status  = 2, 不理解请移步 python 面向对象 章节
                    Base.status = 2
                    self.reset_layout = True  # 布局 下一盘 游戏的 元素
                    return  # 退出按钮点击后直接返回

                # 最后判断点击的是水果（游戏区域）
                elif self.matrix_topleft[0] < mouse_x < \
                        self.matrix_topleft[0] + self._cell_size * self._width \
                        and self.matrix_topleft[1] < mouse_y < \
                        self.matrix_topleft[1] + self._cell_size * self._height:
                    mouse_selected = self.xy_cell(mouse_x, mouse_y)

                    # 如果锤子道具被选中，则消除当前点击的水果
                    if self.hammer_selected:
                        self.use_hammer(mouse_selected[0], mouse_selected[1])
                        self.hammer_selected = False
                    else:
                        # 记录当前鼠标点击的 小方块
                        self.cur_sel = mouse_selected

                        # 判断前后点击的两个水果是否相邻
                        if (self.last_sel[0] == self.cur_sel[0] and \
                            abs(self.last_sel[1] - self.cur_sel[1]) == 1) or \
                                (self.last_sel[1] == self.cur_sel[1] and \
                                 abs(self.last_sel[0] - self.cur_sel[0]) == 1):
                            self.exchange_status = 1  # 确定相邻， 交换值
                else:
                    self.cur_sel = [-1, -1]  # 处理无效的 点击

    # 缓存 调用此函数不同参数时的结果
    @lru_cache(None)  # 必须要有 一个 参数， None 代表 不限
    def cell_xy(self, row, col):
        """ 矩阵索引 转  坐标 """
        return int(Base.matrix_topleft[0] + col * Base._cell_size), \
            int(Base.matrix_topleft[1] + row * Base._cell_size)

    @lru_cache(None)
    def xy_cell(self, x, y):
        """ 坐标 转 矩阵索引 """
        return int((y - Base.matrix_topleft[1]) / Base._cell_size), \
            int((x - Base.matrix_topleft[0]) / Base._cell_size)

    def reset_animal(self):
        """ 对矩阵中的小方块 随机 分配 水果 """
        if self.reset_layout:
            for i in range(self._height):
                for j in range(self._width):
                    self.animal[i][j] = random.randint(0, 5)
        self.reset_layout = False

    def exist_right(self, row, col, num):
        """ 判断 self.animal[i][j] 元素  右边  是否存在与其自身
            图像相同的 num - 1 个  图像 """
        if col <= self._width - num:
            for item in range(num):
                if self.animal[row][col] != self.animal[row][col + item] \
                        or self.animal[row][col] == -2:
                    break
            else:
                return True
            return False
        else:
            return False

    def exist_down(self, row, col, num):
        """ 判断 self.animal[i][j] 元素  下方是否存在与其
            自身图像 相同的 num - 1 个  图像 """
        if row <= self._height - num:
            for item in range(num):
                if self.animal[row][col] != self.animal[row + item][col] \
                        or self.animal[row][col] == -2:
                    break
            else:
                return True
            return False
        else:
            return False

    def exist_left(self, row, col, num):
        """ 判断 self.animal[i][j] 元素  左方  是否存在与其
            自身图像相同的 num - 1 个  图像 """
        if col >= num - 1:
            for item in range(num):
                if self.animal[row][col] != self.animal[row][col - item] \
                        or self.animal[row][col] == -2:
                    break
            else:
                return True
            return False
        else:
            return False

    def change_right(self, row, col, num):
        """ 改变 当前水果及 右边的 num 个水果 为 消除 状态 """
        for item in range(num):
            self.animal[row][col + item] = -2

    def change_down(self, row, col, num):
        for item in range(num):
            self.animal[row + item][col] = -2

    def change_left(self, row, col, num):
        for item in range(num):
            self.animal[row][col - item] = -2

    def cal_score(self, destory_animal_num):
        """ 统计当前分数 """
        # 计算本次消除的分数
        current_elimination_score = 0
        for k, num in enumerate(destory_animal_num):
            current_elimination_score += self.every_animal_score[k] * num

        # 累加到总分数，而不是重置
        self.score += current_elimination_score

    def get_score(self):
        """ 获取当前得分 """
        return self.score

    def record_score(self):
        """ 记录每场游戏得分 """
        if self.score != 0:
            self.score_list.append(self.score)
            self.destory_animal_num = [0, 0, 0, 0, 0, 0]
            self.score = 0  # 分数 复位 归零

    def is_death_map(self):
        """ 判断 当前 是否 为 死图  """
        for i in range(self._width):
            for j in range(self._height):
                # 边界判断
                if i >= 1 and j >= 1 and i <= 7 and j <= 6:
                    if self.animal[i][j] == self.animal[i][j + 1]:
                        """e     b
                             e e 
                           b     e
                        """
                    if (self.animal[i][j] in [self.animal[i - 1][j - 1], \
                                              self.animal[i + 1][j - 1]] \
                        and self.animal[i][j - 1] != -1) or \
                            (self.animal[i][j] in [self.animal[i - 1][j + 2], \
                                                   self.animal[i + 1][j + 2]] \
                             and self.animal[i][j + 2] != -1):
                        self.death_sign = False
                        break

                if i >= 1 and j >= 1 and i <= 6 and j <= 7:
                    if self.animal[i][j] == self.animal[i + 1][j]:
                        if (self.animal[i][j] in [self.animal[i - 1][j - 1], \
                                                  self.animal[i - 1][j + 1]] \
                            and self.animal[i - 1][j] != -1) or \
                                (self.animal[i][j] in [self.animal[i + 2][j - 1], \
                                                       self.animal[i + 2][j + 1]] \
                                 and self.animal[i + 2][j] != -1):
                            """e   b
                                 e
                                 e 
                               c   e"""
                            self.death_sign = False
                            break

                elif i >= 1 and j >= 1 and i <= 7 and j <= 7:
                    if self.animal[i - 1][j - 1] == self.animal[i][j]:
                        if (self.animal[i][j] == self.animal[i - 1][j + 1] \
                            and self.animal[i - 1][j] != -1) \
                                or (self.animal[i][j] == self.animal[i + 1][j - 1] \
                                    and self.animal[i][j - 1] != -1):
                            """e   e      e   b
                                 e          e
                               c          e    """
                            self.death_sign = False
                            break

                    if self.animal[i][j] == self.animal[i + 1][j + 1]:
                        if (self.animal[i][j] == self.animal[i - 1][j + 1] \
                            and self.animal[i][j + 1] != -1) \
                                or (self.animal[i][j] == self.animal[i + 1][j - 1] \
                                    and self.animal[i + 1][j] != -1):
                            """    e          b
                                 e          e
                               b   e      e   e"""
                            self.death_sign = False
                            break

    def judge_time(self):
        """ 判断 游戏时间 是否超时  """
        self.end_time = pygame.time.get_ticks()  # 更新结束时间
        # 避免 在 self.status = 2 的 情况下更新 self.end_time ,
        # 从而使 self.time_is_over == True
        if self.status == 1:
            # 直接计算运行时间
            self.running_time = self.end_time - self.start_time
            if self.running_time >= self.TIMEOUT:
                self.time_is_over = True

    def stop_game(self, star_image=None):
        """ 结束 本场游戏， 进入 排行榜 的界面  """
        if self.status == 1:
            # 游戏死图
            if self.death_sign:
                pygame.time.delay(500)
                Element(Element.none_animal, Element.none_animal_posi).draw(self.screen)
                pygame.display.flip()
                pygame.time.delay(500)
                Base.status = 2  # 需要为  Base.status  = 2, 结束本场游戏
                self.reset_layout = True  # 布局下一盘游戏的元素
                self.time_is_over = False

                # 停止背景音乐
                if self.music_playing:
                    pygame.mixer.Channel(0).stop()
                    self.music_playing = False

                # 只在游戏正常结束时更新成就
                if not self.time_is_over:
                    # 更新成就统计数据
                    self.update_achievement_stats()
                    # 检查并显示新成就
                    self.check_achievements()

                # 记录本场游戏得分
                self.record_score()
                Base.status = 2  # 需要为  Base.status  = 2, 结束本场游戏
                self.reset_layout = True  # 布局下一盘游戏的元素
                self.time_is_over = False
            else:
                self.death_sign = True
            # 游戏超时
            if self.time_is_over:
                pygame.time.delay(600)  # 暂停程序一段时间
                # 绘制 "时间到了" 图片
                if star_image:
                    Element(star_image, Element.time_is_over_posi).draw(self.screen)
                else:
                    Element(Element.time_is_over_image, Element.time_is_over_posi).draw(self.screen)
                pygame.display.flip()
                pygame.time.delay(1300)  # 暂停程序一段时间, 避免 "game over" 图片 一闪而过.

                # 游戏超时结束时也更新成就
                self.update_achievement_stats()
                self.check_achievements()

                # 记录本场游戏得分（游戏超时情况）
                self.record_score()

                Base.status = 2  # 需要为  Base.status  = 2, 结束本场 游戏
                self.reset_layout = True  # 布局 下一盘 游戏的 元素
                self.time_is_over = False

                # 停止背景音乐
                if self.music_playing:
                    pygame.mixer.Channel(0).stop()
                    self.music_playing = False

    def reset_achievement_stats(self):
        """重置每局游戏的成就统计数据（保留已解锁成就）"""
        # 重置当前游戏的统计数据
        self.max_combo = 0
        self.current_combo = 0

        # 重置成就管理器中的当前游戏数据
        self.achievement_manager.stats["current_game_score"] = 0
        self.achievement_manager.stats["current_game_combo"] = 0
        self.achievement_manager.stats["single_elimination_score"] = 0

        # 重置水果消除计数（当前游戏）
        for i in range(6):
            self.destory_animal_num[i] = 0

        # 保存重置后的统计数据
        self.achievement_manager.save_stats()

    def update_achievement_stats(self):
        """更新成就统计数据（每局游戏从零开始）"""
        # 每局游戏都从零开始，不需要更新累计统计数据
        # 只检查当前游戏的成就
        self.check_achievements()

    def check_achievements(self):
        """检查并显示新成就"""
        new_achievements = self.achievement_manager.check_achievements()
        for achievement_id in new_achievements:
            self.achievement_manager.show_achievement_popup(achievement_id)

    def check_achievements_during_game(self):
        """游戏过程中实时检查成就（每局游戏从零开始）"""
        # 更新当前游戏数据到成就系统
        self.achievement_manager.stats["current_game_score"] = self.score
        self.achievement_manager.stats["current_game_combo"] = self.max_combo

        # 实时检查当前游戏的成就
        self.check_achievements()

        # 检查并解锁成就
        new_achievements = self.achievement_manager.check_achievements()

        # 如果有新成就解锁，显示弹窗
        for achievement_id in new_achievements:
            self.achievement_manager.show_achievement_popup(achievement_id)

    def handle_achievement_button_click(self, mouse_pos):
        """处理成就按钮点击"""
        if self.achievement_button_rect.collidepoint(mouse_pos):
            # 显示成就面板
            close_button, panel_rect = self.achievement_manager.draw_achievement_panel()

            # 等待用户点击关闭按钮
            waiting_for_close = True
            while waiting_for_close:
                for event in pygame.event.get():
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        mouse_x, mouse_y = event.pos
                        # 将鼠标坐标转换为面板坐标系
                        panel_mouse_x = mouse_x - panel_rect.x
                        panel_mouse_y = mouse_y - panel_rect.y

                        if close_button.collidepoint(panel_mouse_x, panel_mouse_y):
                            waiting_for_close = False
                            break
                pygame.time.delay(100)

            # 重新绘制游戏界面
            self.start_game_init()
            return True
        return False

    def reset_game(self):
        """重置游戏状态，用于"再来一局"功能"""
        self.score = 0  # 分数清零
        self.destory_animal_num = [0, 0, 0, 0, 0, 0]  # 水果消除计数清零
        self.death_sign = False  # 重置死图标志
        self.time_is_over = False  # 重置超时标志
        self.reset_layout = True  # 重置布局标志

        # 重新开始倒计时（新游戏开始时间）
        self.start_time = pygame.time.get_ticks()
        self.running_time = 0  # 重置运行时间，重新开始倒计时

    def reset_achievement_stats(self):
        """重置每局游戏的成就统计数据（保留已解锁成就）"""
        # 重置当前游戏的统计数据
        self.max_combo = 0
        self.current_combo = 0

        # 重置成就管理器中的当前游戏数据
        self.achievement_manager.stats["current_game_score"] = 0
        self.achievement_manager.stats["current_game_combo"] = 0
        self.achievement_manager.stats["single_elimination_score"] = 0

        # 重置水果消除计数（当前游戏）
        for i in range(6):
            self.destory_animal_num[i] = 0

        # 保存重置后的统计数据
        self.achievement_manager.save_stats()

    def update_achievement_stats(self):
        """更新成就统计数据（每局游戏从零开始）"""
        # 每局游戏都从零开始，不需要更新累计统计数据
        # 只检查当前游戏的成就
        self.check_achievements()

    def check_achievements(self):
        """检查并显示新成就"""
        new_achievements = self.achievement_manager.check_achievements()
        for achievement_id in new_achievements:
            self.achievement_manager.show_achievement_popup(achievement_id)

    def check_achievements_during_game(self):
        """游戏过程中实时检查成就（每局游戏从零开始）"""
        # 更新当前游戏数据到成就系统
        self.achievement_manager.stats["current_game_score"] = self.score
        self.achievement_manager.stats["current_game_combo"] = self.max_combo

        # 实时检查当前游戏的成就
        self.check_achievements()

        # 检查并解锁成就
        new_achievements = self.achievement_manager.check_achievements()

        # 如果有新成就解锁，显示弹窗
        for achievement_id in new_achievements:
            self.achievement_manager.show_achievement_popup(achievement_id)

    def handle_achievement_button_click(self, mouse_pos):
        """处理成就按钮点击"""
        if self.achievement_button_rect.collidepoint(mouse_pos):
            # 显示成就面板
            close_button, panel_rect = self.achievement_manager.draw_achievement_panel()

            # 等待用户点击关闭按钮
            waiting_for_close = True
            while waiting_for_close:
                for event in pygame.event.get():
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        mouse_x, mouse_y = event.pos
                        # 将鼠标坐标转换为面板坐标系
                        panel_mouse_x = mouse_x - panel_rect.x
                        panel_mouse_y = mouse_y - panel_rect.y

                        if close_button.collidepoint(panel_mouse_x, panel_mouse_y):
                            waiting_for_close = False
                            break
                pygame.time.delay(100)

            # 重新绘制游戏界面
            self.start_game_init()
            return True
        return False

    def reset_game(self):
        """重置游戏状态，用于"再来一局"功能"""
        self.score = 0  # 分数清零
        self.destory_animal_num = [0, 0, 0, 0, 0, 0]  # 水果消除计数清零
        self.death_sign = False  # 重置死图标志
        self.time_is_over = False  # 重置超时标志
        self.reset_layout = True  # 重置布局标志

        # 重新开始倒计时（新游戏开始时间）
        self.start_time = pygame.time.get_ticks()
        self.running_time = 0  # 重置运行时间，重新开始倒计时

