import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import numpy as np
from typing import Dict, List, Tuple, Any
import textwrap
import matplotlib.font_manager as fm

# Set matplotlib to use a font that supports Russian and emojis
plt.rcParams['font.family'] = ['DejaVu Sans', 'Arial Unicode MS', 'Arial', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

class MindmapGenerator:
    """Генератор mindmap на основе данных анкеты"""
    
    def __init__(self):
        self.colors = {
            'center': '#667eea',
            'dreams': '#f093fb',
            'values': '#4facfe',
            'goals': '#43e97b',
            'strengths': '#38f9d7',
            'weaknesses': '#fea76a',
            'current': '#fd79a8',
            'success': '#6c5ce7'
        }
        
        self.category_colors = {
            'career': '#fd79a8',
            'family': '#fdcb6e',
            'relationships': '#6c5ce7',
            'finances': '#00b894',
            'development': '#0984e3',
            'health': '#e84393',
            'spirituality': '#a29bfe',
            'other': '#636e72'
        }
    
    def generate_mindmap(self, analysis: Dict[str, Any], user_name: str = "Пользователь") -> str:
        """Создает mindmap и возвращает путь к файлу"""
        
        # Создаем фигуру с высоким DPI для качественного изображения
        fig, ax = plt.subplots(1, 1, figsize=(16, 12), dpi=150)
        ax.set_xlim(-10, 10)
        ax.set_ylim(-8, 8)
        ax.axis('off')
        ax.set_aspect('equal')
        
        # Центральный узел
        center = (0, 0)
        self._draw_center_node(ax, center, f"Стратегия\n{user_name}")
        
        # Основные ветки
        branches = []
        
        # 1. Мечты и ценности (верх)
        if 'dreams_values_analysis' in analysis:
            dreams_pos = (0, 4.5)
            branches.append(('dreams', dreams_pos, 'Мечты и ценности'))
            self._draw_branch(ax, center, dreams_pos, self.colors['dreams'])
            self._draw_node(ax, dreams_pos, 'Мечты и\nценности', self.colors['dreams'], size='large')
            
            # Статус совпадения
            status = "Совпадают ✓" if analysis['dreams_values_analysis'].get('has_alignment') else "Не совпадают ⚠"
            status_pos = (0, 3.2)
            self._draw_small_node(ax, status_pos, status, '#2ecc71' if analysis['dreams_values_analysis'].get('has_alignment') else '#e74c3c')
            self._draw_branch(ax, dreams_pos, status_pos, '#95a5a6', thin=True)
        
        # 2. Цели (справа)
        if 'goals_analysis' in analysis:
            goals_main_pos = (6, 2)
            branches.append(('goals', goals_main_pos, 'Цели'))
            self._draw_branch(ax, center, goals_main_pos, self.colors['goals'])
            self._draw_node(ax, goals_main_pos, 'Цели', self.colors['goals'], size='large')
            
            # Подцели по категориям
            goal_positions = [
                (8, 3.5, 'career'),
                (8, 2.5, 'family'),
                (8, 1.5, 'finances'),
                (8, 0.5, 'development'),
                (8, -0.5, 'relationships')
            ]
            
            category_names = {
                'career': 'Карьера',
                'family': 'Семья',
                'finances': 'Финансы',
                'development': 'Развитие',
                'relationships': 'Отношения'
            }
            
            for x, y, category in goal_positions:
                if category in [goal_data.get('category') for goal_data in analysis['goals_analysis'].values()]:
                    pos = (x, y)
                    color = self.category_colors.get(category, '#636e72')
                    name = category_names.get(category, category.title())
                    self._draw_small_node(ax, pos, name, color)
                    self._draw_branch(ax, goals_main_pos, pos, color, thin=True)
        
        # 3. Сильные стороны (левый верх)
        if 'swot_analysis' in analysis and analysis['swot_analysis'].get('strengths'):
            strengths_pos = (-6, 3)
            branches.append(('strengths', strengths_pos, 'Сильные стороны'))
            self._draw_branch(ax, center, strengths_pos, self.colors['strengths'])
            self._draw_node(ax, strengths_pos, 'Сильные\nстороны', self.colors['strengths'])
            
            # Ключевые слова из сильных сторон
            strengths_text = analysis['swot_analysis']['strengths']
            keywords = self._extract_keywords(strengths_text)[:3]
            
            for i, keyword in enumerate(keywords):
                kw_pos = (-8, 4 - i * 0.7)
                self._draw_small_node(ax, kw_pos, keyword, '#38f9d7')
                self._draw_branch(ax, strengths_pos, kw_pos, '#38f9d7', thin=True)
        
        # 4. Слабые стороны (левый низ)
        if 'swot_analysis' in analysis and analysis['swot_analysis'].get('weaknesses'):
            weak_pos = (-6, -2)
            branches.append(('weaknesses', weak_pos, 'Области роста'))
            self._draw_branch(ax, center, weak_pos, self.colors['weaknesses'])
            self._draw_node(ax, weak_pos, 'Области\nроста', self.colors['weaknesses'])
        
        # 5. Текущее состояние (низ)
        if 'current_state_analysis' in analysis:
            current_pos = (0, -4.5)
            branches.append(('current', current_pos, 'Текущее состояние'))
            self._draw_branch(ax, center, current_pos, self.colors['current'])
            self._draw_node(ax, current_pos, 'Текущее\nсостояние', self.colors['current'], size='large')
            
            # Оценки по областям
            if 'scores' in analysis['current_state_analysis']:
                scores = analysis['current_state_analysis']['scores']
                positions = [(-3, -6), (-1, -6.5), (1, -6.5), (3, -6)]
                
                for i, (area, score) in enumerate(scores.items()):
                    if i < len(positions):
                        pos = positions[i]
                        area_names = {
                            'work': 'Работа',
                            'family': 'Семья',
                            'relationships': 'Отношения',
                            'finances': 'Финансы'
                        }
                        name = area_names.get(area, area.title())
                        color_intensity = score / 10
                        color = self._blend_colors('#e74c3c', '#2ecc71', color_intensity)
                        
                        self._draw_small_node(ax, pos, f"{name}\n{score}/10", color)
                        self._draw_branch(ax, current_pos, pos, color, thin=True)
        
        # 6. Критерии успеха (правый низ)
        if 'success_criteria' in analysis:
            success_pos = (6, -3)
            branches.append(('success', success_pos, 'Успех'))
            self._draw_branch(ax, center, success_pos, self.colors['success'])
            self._draw_node(ax, success_pos, 'Критерии\nуспеха', self.colors['success'])
        
        # Добавляем заголовок
        fig.suptitle('🧠 Персональная карта стратегии развития', 
                    fontsize=20, fontweight='bold', y=0.95)
        
        # Сохраняем файл
        mindmap_path = f"out/mindmap_{hash(str(analysis))}.png"
        os.makedirs("out", exist_ok=True)
        
        plt.tight_layout()
        plt.savefig(mindmap_path, dpi=300, bbox_inches='tight', 
                   facecolor='white', edgecolor='none', format='png')
        plt.close()
        
        return mindmap_path
    
    def _draw_center_node(self, ax, pos: Tuple[float, float], text: str):
        """Рисует центральный узел"""
        circle = patches.Circle(pos, 1.2, facecolor=self.colors['center'], 
                              edgecolor='white', linewidth=3, alpha=0.9)
        ax.add_patch(circle)
        
        # Добавляем текст
        ax.text(pos[0], pos[1], text, ha='center', va='center', 
               fontsize=12, fontweight='bold', color='white',
               wrap=True)
    
    def _draw_node(self, ax, pos: Tuple[float, float], text: str, color: str, size: str = 'medium'):
        """Рисует узел"""
        radius = 0.8 if size == 'large' else 0.6
        
        circle = patches.Circle(pos, radius, facecolor=color, 
                              edgecolor='white', linewidth=2, alpha=0.9)
        ax.add_patch(circle)
        
        fontsize = 10 if size == 'large' else 9
        ax.text(pos[0], pos[1], text, ha='center', va='center', 
               fontsize=fontsize, fontweight='bold', color='white')
    
    def _draw_small_node(self, ax, pos: Tuple[float, float], text: str, color: str):
        """Рисует маленький узел"""
        # Подгоняем размер под текст
        text_lines = text.split('\n')
        width = max(len(line) for line in text_lines) * 0.08 + 0.3
        height = len(text_lines) * 0.15 + 0.2
        
        rect = FancyBboxPatch(
            (pos[0] - width/2, pos[1] - height/2), width, height,
            boxstyle="round,pad=0.05", facecolor=color, 
            edgecolor='white', linewidth=1, alpha=0.9
        )
        ax.add_patch(rect)
        
        ax.text(pos[0], pos[1], text, ha='center', va='center', 
               fontsize=8, fontweight='bold', color='white')
    
    def _draw_branch(self, ax, start: Tuple[float, float], end: Tuple[float, float], 
                    color: str, thin: bool = False):
        """Рисует ветку между узлами"""
        linewidth = 2 if thin else 4
        alpha = 0.6 if thin else 0.8
        
        ax.plot([start[0], end[0]], [start[1], end[1]], 
               color=color, linewidth=linewidth, alpha=alpha,
               solid_capstyle='round')
    
    def _extract_keywords(self, text: str, max_words: int = 5) -> List[str]:
        """Извлекает ключевые слова из текста"""
        # Простая логика извлечения ключевых слов
        words = text.split()
        # Фильтруем служебные слова
        stop_words = {'и', 'в', 'на', 'с', 'по', 'для', 'от', 'до', 'при', 'о', 'об', 'я', 'мне', 'меня'}
        keywords = [word.strip('.,!?;:').lower() for word in words 
                   if len(word) > 3 and word.lower() not in stop_words]
        
        # Возвращаем первые несколько уникальных слов
        unique_keywords = []
        for kw in keywords:
            if kw not in unique_keywords and len(unique_keywords) < max_words:
                unique_keywords.append(kw.capitalize())
        
        return unique_keywords
    
    def _blend_colors(self, color1: str, color2: str, ratio: float) -> str:
        """Смешивает два цвета по соотношению"""
        # Простая интерполяция цветов
        if ratio <= 0.3:
            return color1  # красный для низких оценок
        elif ratio <= 0.7:
            return '#f39c12'  # оранжевый для средних
        else:
            return color2  # зеленый для высоких оценок