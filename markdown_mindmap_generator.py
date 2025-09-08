import os
import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import subprocess
import tempfile


@dataclass
class PersonInfo:
    """Информация о персоне"""
    name: str
    age: Optional[int] = None
    occupation: str = ""
    location: str = ""
    
    def __str__(self) -> str:
        parts = [self.name]
        if self.age:
            parts.append(str(self.age))
        if self.occupation:
            parts.append(self.occupation)
        if self.location:
            parts.append(self.location)
        return ", ".join(parts)


class MarkdownMindmapGenerator:
    """Генератор mindmap в формате Markdown с последующим экспортом в PNG"""
    
    def __init__(self):
        self.sections_order = [
            'актуальность',
            'мечты', 
            'ценности',
            'большая_цель_работа',
            'большая_цель_семья',
            'большая_цель_отношения',
            'большая_цель_финансы',
            'большая_цель_развитие',
            'сильные_стороны',
            'слабые_стороны',
            'прошлое',
            'текущее_состояние',
            'результат'
        ]
        
        self.section_names = {
            'актуальность': 'Актуальность',
            'мечты': 'Мечты',
            'ценности': 'Ценности', 
            'большая_цель_работа': 'Большая цель (Работа)',
            'большая_цель_семья': 'Большая цель (Семья)',
            'большая_цель_отношения': 'Большая цель (Отношения)',
            'большая_цель_финансы': 'Большая цель (Финансы)',
            'большая_цель_развитие': 'Большая цель (Личное развитие)',
            'сильные_стороны': 'Сильные стороны',
            'слабые_стороны': 'Слабые стороны',
            'прошлое': 'Прошлое',
            'текущее_состояние': 'Текущее состояние',
            'результат': 'Результат'
        }

    def parse_questionnaire_data(self, answers_dict: Dict[int, str], user_info: Dict[str, Any]) -> Dict[str, Any]:
        """Парсит данные анкеты согласно спецификации"""
        
        # Извлекаем информацию о персоне
        person = PersonInfo(
            name=user_info.get('name', 'Пользователь'),
            age=user_info.get('age'),
            occupation=self._extract_occupation(answers_dict.get(0, '')),  # Из вопроса "Где работаете/Чем занимаетесь"
            location=user_info.get('location', '')
        )
        
        # Парсим ответы по секциям (адаптируем под реальные индексы вопросов)
        parsed_data = {
            'person': person,
            'актуальность': self._extract_key_points(answers_dict.get(0, '')),
            'мечты': self._extract_key_points(answers_dict.get(1, '')),
            'ценности': self._extract_list_items(answers_dict.get(2, '')),
            'большая_цель_работа': self._parse_goal(answers_dict.get(3, '')),
            'большая_цель_семья': self._parse_goal(answers_dict.get(4, '')),
            'большая_цель_отношения': self._parse_goal(answers_dict.get(5, '')),
            'большая_цель_финансы': self._parse_goal(answers_dict.get(6, '')),
            'большая_цель_развитие': self._parse_goal(answers_dict.get(7, '')),
            'сильные_стороны': self._extract_list_items(answers_dict.get(8, '')),
            'слабые_стороны': self._extract_list_items(answers_dict.get(9, '')),
            'прошлое': self._extract_key_points(answers_dict.get(10, '')),
            'текущее_состояние': self._parse_current_state(answers_dict.get(11, '')),
            'результат': self._extract_list_items(answers_dict.get(12, ''))
        }
        
        return parsed_data

    def _extract_occupation(self, text: str) -> str:
        """Извлекает профессию из текста"""
        if not text:
            return ""
        
        # Ищем ключевые слова профессий
        professions = [
            'директор', 'менеджер', 'программист', 'дизайнер', 'врач', 'учитель',
            'предприниматель', 'консультант', 'аналитик', 'маркетолог', 'продавец',
            'домохозяйка', 'студент', 'пенсионер', 'фрилансер', 'руководитель'
        ]
        
        text_lower = text.lower()
        for prof in professions:
            if prof in text_lower:
                return prof.capitalize()
        
        # Если не найдено, берем первые 2-3 слова
        words = text.split()[:3]
        return " ".join(words) if words else ""

    def _extract_key_points(self, text: str) -> List[str]:
        """Извлекает ключевые пункты из текста"""
        if not text:
            return []
        
        # Разбиваем на предложения и берем ключевые фразы
        sentences = re.split(r'[.!?]+', text)
        key_points = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 10:  # Только значимые предложения
                # Укорачиваем до ключевой фразы (максимум 6-8 слов)
                words = sentence.split()
                if len(words) > 8:
                    key_phrase = " ".join(words[:8]) + "..."
                else:
                    key_phrase = sentence
                key_points.append(key_phrase)
        
        return key_points[:3]  # Максимум 3 пункта

    def _extract_list_items(self, text: str) -> List[str]:
        """Извлекает элементы списка из текста"""
        if not text:
            return []
        
        # Ищем списки, разделенные запятыми, точками с запятой или переносами строк
        items = []
        
        # Разбиваем по различным разделителям
        for delimiter in [',', ';', '\n', '.']:
            if delimiter in text:
                items = [item.strip() for item in text.split(delimiter)]
                break
        
        if not items:
            # Если разделители не найдены, делим по словам и группируем
            words = text.split()
            # Группируем по 2-3 слова
            for i in range(0, len(words), 3):
                phrase = " ".join(words[i:i+3])
                items.append(phrase)
        
        # Очищаем и ограничиваем
        cleaned_items = []
        for item in items:
            item = item.strip(' .,;-')
            if len(item) > 2:
                cleaned_items.append(item)
        
        return cleaned_items[:5]  # Максимум 5 элементов

    def _parse_goal(self, text: str) -> Dict[str, Any]:
        """Парсит цель с выделением основной цели и шагов"""
        if not text:
            return {'цель': '', 'шаги': []}
        
        # Ищем основную цель (обычно в начале)
        sentences = text.split('.')
        goal = sentences[0].strip() if sentences else text[:50] + "..."
        
        # Ищем шаги (слова типа "нужно", "планирую", "буду", "хочу")
        steps_keywords = ['нужно', 'планирую', 'буду', 'хочу', 'собираюсь', 'намерен']
        steps = []
        
        for sentence in sentences[1:]:
            sentence = sentence.strip()
            if any(keyword in sentence.lower() for keyword in steps_keywords):
                step = sentence[:40] + "..." if len(sentence) > 40 else sentence
                steps.append(step)
        
        # Если шагов не найдено, создаем общие шаги
        if not steps:
            steps = ['Планирование', 'Реализация', 'Достижение результата']
        
        return {
            'цель': goal,
            'шаги': steps[:3]  # Максимум 3 шага
        }

    def _parse_current_state(self, text: str) -> Dict[str, str]:
        """Парсит текущее состояние с извлечением оценок"""
        if not text:
            return {}
        
        # Ищем числовые оценки в формате "работа 7", "семья: 8/10" и т.д.
        scores = {}
        areas = ['работа', 'семья', 'отношения', 'финансы', 'здоровье', 'развитие']
        
        text_lower = text.lower()
        
        for area in areas:
            # Ищем паттерны типа "работа 7", "семья: 8/10", "отношения - 5"
            patterns = [
                rf'{area}[:\s\-]*(\d+)',
                rf'{area}[:\s\-]*(\d+)/10',
                rf'(\d+).*{area}',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, text_lower)
                if match:
                    score = int(match.group(1))
                    if 1 <= score <= 10:
                        scores[area.capitalize()] = f"{score}/10"
                    break
        
        # Если оценок не найдено, ищем общие числа от 1 до 10
        if not scores:
            numbers = re.findall(r'\b([1-9]|10)\b', text)
            if numbers:
                default_areas = ['Общее состояние', 'Удовлетворенность', 'Прогресс']
                for i, num in enumerate(numbers[:3]):
                    area_name = default_areas[i] if i < len(default_areas) else f"Область {i+1}"
                    scores[area_name] = f"{num}/10"
        
        return scores

    def generate_markdown(self, data: Dict[str, Any]) -> str:
        """Генерирует Markdown для mindmap"""
        
        person = data['person']
        markdown_lines = []
        
        # Заголовок с именем и описанием персоны
        markdown_lines.append(f"# {person}")
        markdown_lines.append("")
        
        # Проходим по секциям в фиксированном порядке
        for section_key in self.sections_order:
            if section_key not in data:
                continue
                
            section_data = data[section_key]
            if not section_data:
                continue
                
            section_name = self.section_names[section_key]
            markdown_lines.append(f"## {section_name}")
            
            # Обрабатываем различные типы данных
            if section_key.startswith('большая_цель_'):
                if isinstance(section_data, dict) and section_data.get('цель'):
                    markdown_lines.append(f"- **Цель:** {section_data['цель']}")
                    if section_data.get('шаги'):
                        steps_str = " → ".join(section_data['шаги'])
                        markdown_lines.append(f"- **Шаги:** {steps_str}")
                        
            elif section_key == 'текущее_состояние':
                if isinstance(section_data, dict):
                    for area, score in section_data.items():
                        markdown_lines.append(f"- **{area}:** {score}")
                        
            elif isinstance(section_data, list):
                for item in section_data:
                    markdown_lines.append(f"- {item}")
                    
            elif isinstance(section_data, str):
                markdown_lines.append(f"- {section_data}")
                
            markdown_lines.append("")
        
        return "\n".join(markdown_lines)

    def compile_to_png(self, markdown_content: str, output_path: str) -> str:
        """Компилирует Markdown в PNG"""
        
        try:
            # Пытаемся использовать pandoc + graphviz для создания mindmap
            return self._compile_with_pandoc(markdown_content, output_path)
        except:
            try:
                # Fallback: используем matplotlib для создания простой схемы
                return self._compile_with_matplotlib(markdown_content, output_path)
            except Exception as e:
                print(f"PNG compilation failed: {e}")
                return None

    def _compile_with_pandoc(self, markdown_content: str, output_path: str) -> str:
        """Компиляция с использованием pandoc (если доступен)"""
        
        # Создаем временный файл
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as tmp_md:
            tmp_md.write(markdown_content)
            tmp_md_path = tmp_md.name
        
        try:
            # Пытаемся использовать pandoc для конвертации
            cmd = [
                'pandoc', 
                tmp_md_path,
                '-o', output_path,
                '--standalone'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                return output_path
            else:
                raise Exception(f"Pandoc failed: {result.stderr}")
                
        finally:
            os.unlink(tmp_md_path)

    def _compile_with_matplotlib(self, markdown_content: str, output_path: str) -> str:
        """Fallback компиляция с использованием matplotlib"""
        
        import matplotlib.pyplot as plt
        import matplotlib.patches as patches
        from matplotlib.patches import FancyBboxPatch
        import textwrap
        
        # Парсим markdown для извлечения структуры
        lines = markdown_content.split('\n')
        
        fig, ax = plt.subplots(1, 1, figsize=(16, 20), dpi=150)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 24)
        ax.axis('off')
        
        y_pos = 23
        colors = ['#667eea', '#f093fb', '#4facfe', '#43e97b', '#38f9d7', '#fea76a', '#fd79a8', '#6c5ce7']
        color_idx = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                y_pos -= 0.3
                continue
                
            if line.startswith('# '):
                # Главный заголовок
                title = line[2:]
                ax.text(5, y_pos, title, ha='center', va='center', 
                       fontsize=18, fontweight='bold', 
                       bbox=dict(boxstyle="round,pad=0.5", facecolor=colors[0], alpha=0.8))
                y_pos -= 1.5
                
            elif line.startswith('## '):
                # Заголовки секций
                section_title = line[3:]
                color = colors[color_idx % len(colors)]
                ax.text(1, y_pos, section_title, ha='left', va='center',
                       fontsize=14, fontweight='bold', color='white',
                       bbox=dict(boxstyle="round,pad=0.3", facecolor=color, alpha=0.9))
                y_pos -= 0.8
                color_idx += 1
                
            elif line.startswith('- '):
                # Элементы списка
                item_text = line[2:]
                # Обрезаем слишком длинные строки
                if len(item_text) > 60:
                    item_text = item_text[:57] + "..."
                    
                ax.text(2, y_pos, f"• {item_text}", ha='left', va='center',
                       fontsize=10, wrap=True)
                y_pos -= 0.5
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                   facecolor='white', edgecolor='none', format='png')
        plt.close()
        
        return output_path

    def generate_mindmap(self, answers_dict: Dict[int, str], user_info: Dict[str, Any], 
                        output_dir: str = "out") -> tuple[str, str]:
        """Генерирует markdown и PNG mindmap"""
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Парсим данные
        parsed_data = self.parse_questionnaire_data(answers_dict, user_info)
        
        # Генерируем markdown
        markdown_content = self.generate_markdown(parsed_data)
        
        # Сохраняем markdown
        markdown_path = os.path.join(output_dir, "mindmap_output.md")
        with open(markdown_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        # Компилируем в PNG
        png_path = os.path.join(output_dir, "mindmap.png")
        compiled_png = self.compile_to_png(markdown_content, png_path)
        
        if compiled_png:
            print(f"Mindmap generated: {markdown_path}, {compiled_png}")
            return markdown_path, compiled_png
        else:
            print(f"Mindmap markdown generated: {markdown_path}")
            return markdown_path, None