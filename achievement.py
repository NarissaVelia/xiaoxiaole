import pygame
import json
import os
from .base import Base
from .entity import Font_Fact, Element


class AchievementManager(Base):
    """
    成就系统管理类
    """

    # 成就定义（每局游戏从零开始）
    ACHIEVEMENTS = {
        "first_blood": {
            "name": "初露锋芒",
            "description": "单场游戏得分超过100分",
            "icon": "static/img/achievement_first.png",
            "condition": lambda stats: stats.get("current_game_score", 0) >= 100
        },
        "fruit_master": {
            "name": "水果大师",
            "description": "单场游戏得分超过280分",
            "icon": "static/img/achievement_master.png",
            "condition": lambda stats: stats.get("current_game_score", 0) >= 280
        },
        "combo_king": {
            "name": "连击之王",
            "description": "达成10连击以上",
            "icon": "static/img/achievement_combo.png",
            "condition": lambda stats: stats.get("current_game_combo", 0) >= 10
        },
        "score_master": {
            "name": "得分高手",
            "description": "单场游戏得分超过10分",
            "icon": "static/img/achievement_score.png",
            "condition": lambda stats: stats.get("current_game_score", 0) >= 10
        }
    }

    def __init__(self, screen=None):
        super(AchievementManager, self).__init__()
        self.stats_file = "achievement_stats.json"
        self.achievements_file = "achievements.json"
        self.screen = screen
        # 加载统计数据和已解锁成就
        self.stats = self.load_stats()
        self.unlocked_achievements = self.load_achievements()

    def load_stats(self):
        """加载游戏统计数据（成就系统从零开始，但保留计分器累计功能）"""
        default_stats = {
            "games_played": 0,
            "max_score": 0,
            "max_combo": 0,
            "single_elimination_score": 0,  # 单次消除最高分数
            "fruit_counts": [0, 0, 0, 0, 0, 0],  # 对应6种水果
            "tool_usage": {"hammer": 0, "bomb": 0, "refresh": 0},
            # 当前游戏数据（每局游戏重置）
            "current_game_score": 0,
            "current_game_combo": 0
        }

        # 只返回当前游戏数据，不加载累计数据
        return {
            "current_game_score": 0,
            "current_game_combo": 0
        }

    def save_stats(self):
        """保存游戏统计数据（每局游戏从零开始，无需保存）"""
        # 每局游戏都从零开始，不需要保存统计数据
        pass

    def load_achievements(self):
        """加载已解锁的成就（每局游戏从零开始）"""
        # 每局游戏都从零开始，不保存已解锁的成就
        return {}

    def save_achievements(self):
        """保存已解锁的成就（每局游戏从零开始，无需保存）"""
        # 每局游戏都从零开始，不需要保存已解锁的成就
        pass

    def check_achievements(self):
        """检查并解锁成就"""
        for achievement_id, achievement in self.ACHIEVEMENTS.items():
            if achievement_id not in self.unlocked_achievements and achievement["condition"](self.stats):
                self.unlocked_achievements[achievement_id] = {
                    "name": achievement["name"],
                    "description": achievement["description"],
                    "icon": achievement["icon"],
                    "unlocked_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                self.save_achievements()
                print(f"成就解锁: {achievement['name']} - {achievement['description']}")

    def update_stat(self, stat_name, value):
        """更新统计数据"""
        if stat_name in self.stats:
            self.stats[stat_name] = value
            self.save_stats()

    def save_achievements(self):
        """保存已解锁的成就（每局游戏从零开始，无需保存）"""
        # 每局游戏都从零开始，不需要保存已解锁的成就
        pass

    def update_stat(self, stat_name, value=None, increment=1):
        """更新游戏统计（每局游戏从零开始）"""
        # 每局游戏都从零开始，只更新当前游戏数据
        if value is not None:
            self.stats[stat_name] = value
        else:
            self.stats[stat_name] = self.stats.get(stat_name, 0) + increment

    def check_achievements(self):
        """检查并解锁新成就"""
        new_achievements = []

        for achievement_id, achievement_data in self.ACHIEVEMENTS.items():
            if achievement_id not in self.unlocked_achievements:
                if achievement_data["condition"](self.stats):
                    self.unlocked_achievements[achievement_id] = {
                        "name": achievement_data["name"],
                        "description": achievement_data["description"],
                        "icon": achievement_data["icon"],
                        "unlock_time": pygame.time.get_ticks()
                    }
                    new_achievements.append(achievement_id)

        if new_achievements:
            self.save_achievements()

        return new_achievements

    def show_achievement_popup(self, achievement_id):
        """显示成就解锁弹窗"""
        achievement = self.ACHIEVEMENTS[achievement_id]

        # 创建半透明背景
        popup_surface = pygame.Surface((400, 150), pygame.SRCALPHA)
        popup_surface.fill((0, 0, 0, 200))

        # 绘制成就图标和文字
        try:
            icon = pygame.image.load(achievement["icon"]).convert_alpha()
            icon = pygame.transform.scale(icon, (60, 60))
            popup_surface.blit(icon, (20, 45))
        except:
            # 如果图标不存在，使用默认图标
            pass

        # 绘制成就名称和描述
        font_large = pygame.font.Font("static/font/zhengqingke.ttf", 24)
        font_small = pygame.font.Font("static/font/zhengqingke.ttf", 16)

        name_text = font_large.render(achievement["name"], True, (255, 215, 0))
        desc_text = font_small.render(achievement["description"], True, (255, 255, 255))

        popup_surface.blit(name_text, (100, 40))
        popup_surface.blit(desc_text, (100, 80))

        # 显示弹窗
        if self.screen:
            screen_width = self.screen.get_width()
            popup_rect = popup_surface.get_rect(center=(screen_width // 2, 100))
            self.screen.blit(popup_surface, popup_rect)
            pygame.display.flip()

        # 显示3秒后自动消失
        pygame.time.delay(3000)

    def draw_achievement_panel(self):
        """绘制成就面板"""
        # 创建成就面板背景
        panel_surface = pygame.Surface((800, 500), pygame.SRCALPHA)
        panel_surface.fill((0, 0, 0, 220))

        # 绘制标题
        font_title = pygame.font.Font("static/font/zhengqingke.ttf", 32)
        title_text = font_title.render("成就系统", True, (255, 215, 0))
        panel_surface.blit(title_text, (350, 20))

        # 绘制成就进度
        unlocked, total = self.get_achievement_progress()
        progress_text = font_title.render(f"进度: {unlocked}/{total}", True, (255, 255, 255))
        panel_surface.blit(progress_text, (50, 20))

        # 绘制成就列表
        font_name = pygame.font.Font("static/font/zhengqingke.ttf", 20)
        font_desc = pygame.font.Font("static/font/zhengqingke.ttf", 14)

        row, col = 0, 0
        for achievement_id, achievement_data in self.ACHIEVEMENTS.items():
            x = 50 + col * 250
            y = 80 + row * 120

            # 绘制成就项背景
            item_surface = pygame.Surface((220, 100), pygame.SRCALPHA)
            if achievement_id in self.unlocked_achievements:
                item_surface.fill((50, 205, 50, 100))  # 已解锁绿色
            else:
                item_surface.fill((100, 100, 100, 100))  # 未解锁灰色

            # 绘制图标
            try:
                icon = pygame.image.load(achievement_data["icon"]).convert_alpha()
                icon = pygame.transform.scale(icon, (40, 40))
                item_surface.blit(icon, (10, 10))
            except:
                # 如果图标加载失败，绘制默认图标
                pygame.draw.rect(item_surface, (200, 200, 200), (10, 10, 40, 40))

            # 绘制名称和描述
            name_color = (255, 255, 255) if achievement_id in self.unlocked_achievements else (150, 150, 150)
            desc_color = (200, 200, 200) if achievement_id in self.unlocked_achievements else (100, 100, 100)

            name_text = font_name.render(achievement_data["name"], True, name_color)
            desc_text = font_desc.render(achievement_data["description"], True, desc_color)

            item_surface.blit(name_text, (60, 10))
            item_surface.blit(desc_text, (60, 40))

            panel_surface.blit(item_surface, (x, y))

            col += 1
            if col >= 3:
                col = 0
                row += 1

        # 绘制关闭按钮
        close_button = pygame.Rect(700, 450, 80, 30)
        pygame.draw.rect(panel_surface, (200, 50, 50), close_button)
        close_text = font_desc.render("关闭", True, (255, 255, 255))
        panel_surface.blit(close_text, (720, 455))

        # 显示面板
        panel_rect = panel_surface.get_rect(center=(self._screen_size[0] // 2, self._screen_size[1] // 2))
        self.screen.blit(panel_surface, panel_rect)
        pygame.display.flip()

        return close_button, panel_rect

    def get_achievement_progress(self):
        """获取成就完成进度"""
        total = len(self.ACHIEVEMENTS)
        unlocked = len(self.unlocked_achievements)
        return unlocked, total