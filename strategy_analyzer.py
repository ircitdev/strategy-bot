from typing import Dict, List, Tuple, Optional
import re
import httpx
from openai import OpenAI
from openai_helpers import client, OPENAI_API_KEY

# Используем тот же клиент с прокси из openai_helpers
openai_client = client


class StrategyAnalyzer:
    """Интеллектуальный анализатор стратегии пользователя"""
    
    def __init__(self):
        self.goal_categories = {
            'career': ['работа', 'карьера', 'бизнес', 'деньги', 'доход', 'успех', 'профессия', 'должность'],
            'family': ['семья', 'дети', 'жена', 'муж', 'родители', 'брак', 'отношения с близкими'],
            'relationships': ['друзья', 'люди', 'общение', 'отношения', 'социальный', 'команда'],
            'finances': ['финансы', 'деньги', 'доход', 'богатство', 'материальный', 'зарплата', 'накопления'],
            'development': ['развитие', 'обучение', 'навыки', 'знания', 'рост', 'самосовершенствование'],
            'health': ['здоровье', 'спорт', 'физическая форма', 'тело'],
            'spirituality': ['духовность', 'душа', 'смысл', 'предназначение', 'вера', 'медитация']
        }

    def analyze_dreams_vs_values(self, dreams_text: str, values_text: str) -> Dict:
        """Анализ совпадений между мечтами и ценностями"""
        if not OPENAI_API_KEY:
            return self._basic_dreams_values_analysis(dreams_text, values_text)
        
        prompt = f"""
        Проанализируй совпадения между мечтами и ценностями человека:

        МЕЧТЫ: {dreams_text}
        
        ЦЕННОСТИ: {values_text}
        
        Найди совпадения и дай краткую оценку (2-3 предложения):
        - Есть ли совпадения между мечтами и ценностями?
        - Насколько высока вероятность, что мечты являются внутренними, а не навязанными?
        - Какие конкретные совпадения ты видишь?
        
        Ответь кратко и конкретно.
        """
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300
            )
            return {
                'analysis': response.choices[0].message.content.strip(),
                'has_alignment': 'совпад' in response.choices[0].message.content.lower()
            }
        except Exception as e:
            print(f"Dreams-Values analysis error: {e}")
            return self._basic_dreams_values_analysis(dreams_text, values_text)

    def _basic_dreams_values_analysis(self, dreams_text: str, values_text: str) -> Dict:
        """Базовый анализ без OpenAI"""
        dreams_words = set(dreams_text.lower().split())
        values_words = set(values_text.lower().split())
        common_words = dreams_words.intersection(values_words)
        
        has_alignment = len(common_words) > 3
        analysis = f"Найдено {len(common_words)} общих слов между мечтами и ценностями."
        if has_alignment:
            analysis += " Высокая вероятность внутренней мотивации."
        else:
            analysis += " Нет явных совпадений с заявленными ценностями."
            
        return {'analysis': analysis, 'has_alignment': has_alignment}

    def categorize_goals(self, goals: Dict[str, str]) -> Dict[str, Dict]:
        """Категоризация целей по типам"""
        categorized = {}
        
        for goal_key, goal_text in goals.items():
            category = self._detect_goal_category(goal_text.lower())
            categorized[goal_key] = {
                'text': goal_text,
                'category': category,
                'analysis': self._analyze_goal_achievability(goal_text)
            }
        
        return categorized

    def _detect_goal_category(self, goal_text: str) -> str:
        """Определение категории цели"""
        for category, keywords in self.goal_categories.items():
            for keyword in keywords:
                if keyword in goal_text:
                    return category
        return 'other'

    def _analyze_goal_achievability(self, goal_text: str) -> str:
        """Анализ достижимости цели"""
        if not OPENAI_API_KEY:
            return "Цель требует детального планирования и постоянной работы над собой."
        
        prompt = f"""
        Проанализируй цель: {goal_text}
        
        Дай краткую оценку (1-2 предложения):
        - Насколько конкретна и достижима эта цель?
        - Какие ключевые шаги потребуются для её достижения?
        """
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=150
            )
            return response.choices[0].message.content.strip()
        except:
            return "Цель требует детального планирования и постоянной работы над собой."

    def analyze_current_state(self, answers: Dict[str, str]) -> Dict:
        """Анализ текущего состояния на основе ответов"""
        # Извлекаем оценки из ответов (ищем числа от 1 до 10)
        scores = {}
        
        # Предполагаемые вопросы с оценками (нужно адаптировать под реальные вопросы)
        score_questions = {
            'work': 'текущую работу',
            'family': 'отношения в семье', 
            'relationships': 'отношения с людьми',
            'finances': 'финансовый уровень',
            'health': 'здоровье',
            'development': 'личное развитие'
        }
        
        for answer_text in answers.values():
            # Ищем числа от 1 до 10 в тексте
            numbers = re.findall(r'\b([1-9]|10)\b', answer_text)
            if numbers:
                for area, keywords in score_questions.items():
                    if any(word in answer_text.lower() for word in keywords.split()):
                        scores[area] = int(numbers[0])
                        break
        
        return {
            'scores': scores,
            'analysis': self._generate_current_state_analysis(scores)
        }

    def _generate_current_state_analysis(self, scores: Dict[str, int]) -> str:
        """Генерация анализа текущего состояния"""
        if not scores:
            return "Не удалось определить текущие оценки состояния."
        
        total = sum(scores.values())
        avg = total / len(scores)
        
        analysis = f"Средняя оценка текущего состояния: {avg:.1f}/10.\n"
        
        high_scores = [k for k, v in scores.items() if v >= 8]
        low_scores = [k for k, v in scores.items() if v <= 4]
        
        if high_scores:
            analysis += f"Сильные стороны: {', '.join(high_scores)}.\n"
        if low_scores:
            analysis += f"Области для развития: {', '.join(low_scores)}.\n"
            
        return analysis

    def generate_comprehensive_analysis(self, all_answers: Dict[int, str]) -> Dict:
        """Комплексный анализ всех ответов"""
        # Предполагаемая структура вопросов (нужно адаптировать)
        dreams_text = all_answers.get(1, "")  # МЕЧТЫ
        values_text = all_answers.get(2, "")  # ЦЕННОСТИ
        
        goals = {
            'work': all_answers.get(3, ""),      # БОЛЬШАЯ ЦЕЛЬ: работа
            'family': all_answers.get(4, ""),   # СЕМЬЯ
            'relationships': all_answers.get(5, ""), # ОТНОШЕНИЯ
            'finances': all_answers.get(6, ""), # ФИНАНСЫ
            'development': all_answers.get(7, "") # РАЗВИТИЕ
        }
        
        strengths = all_answers.get(8, "")    # СИЛЬНЫЕ СТОРОНЫ
        weaknesses = all_answers.get(9, "")   # СЛАБЫЕ СТОРОНЫ
        past_obstacles = all_answers.get(10, "") # ПРОШЛОЕ
        current_state = all_answers.get(11, "") # ТЕКУЩЕЕ СОСТОЯНИЕ
        success_criteria = all_answers.get(12, "") # РЕЗУЛЬТАТ
        
        return {
            'dreams_values_analysis': self.analyze_dreams_vs_values(dreams_text, values_text),
            'goals_analysis': self.categorize_goals(goals),
            'current_state_analysis': self.analyze_current_state(all_answers),
            'swot_analysis': {
                'strengths': strengths,
                'weaknesses': weaknesses,
                'opportunities': self._extract_opportunities(all_answers),
                'threats': past_obstacles
            },
            'success_criteria': success_criteria,
            'recommendations': self._generate_recommendations(all_answers)
        }

    def _extract_opportunities(self, all_answers: Dict[int, str]) -> str:
        """Извлечение возможностей на основе всех ответов"""
        # Логика извлечения возможностей из сильных сторон и целей
        strengths = all_answers.get(8, "")
        goals_text = " ".join([all_answers.get(i, "") for i in range(3, 8)])
        
        if not OPENAI_API_KEY:
            return "Возможности для развития основаны на ваших сильных сторонах и поставленных целях."
        
        prompt = f"""
        На основе сильных сторон: {strengths}
        И целей: {goals_text}
        
        Определи 2-3 ключевые возможности для развития (1-2 предложения).
        """
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=150
            )
            return response.choices[0].message.content.strip()
        except:
            return "Возможности для развития основаны на ваших сильных сторонах и поставленных целях."

    def _generate_recommendations(self, all_answers: Dict[int, str]) -> str:
        """Генерация рекомендаций"""
        if not OPENAI_API_KEY:
            return "Сосредоточьтесь на развитии сильных сторон и работе со слабыми сторонами для достижения поставленных целей."
        
        # Объединяем ключевые ответы
        key_info = f"""
        Мечты: {all_answers.get(1, "")}
        Ценности: {all_answers.get(2, "")}
        Сильные стороны: {all_answers.get(8, "")}
        Слабые стороны: {all_answers.get(9, "")}
        """
        
        prompt = f"""
        На основе анализа личности человека:
        {key_info}
        
        Дай 3-4 конкретные рекомендации для достижения его целей (каждая в 1-2 предложения).
        """
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300
            )
            return response.choices[0].message.content.strip()
        except:
            return "Сосредоточьтесь на развитии сильных сторон и работе со слабыми сторонами для достижения поставленных целей."