import os
import pdfkit
from jinja2 import Environment, FileSystemLoader
from typing import Dict, Any
from datetime import datetime
from mindmap_generator import MindmapGenerator
from markdown_mindmap_generator import MarkdownMindmapGenerator

def generate_strategy_pdf(path: str, title: str, meta: str, content: str, analysis: Dict[str, Any] = None):
    """Генерация PDF из HTML шаблона с mindmap"""
    
    try:
        # Генерируем новую mindmap согласно спецификации
        mindmap_path = None
        markdown_path = None
        
        if analysis:
            try:
                # Создаем новый генератор markdown mindmap
                markdown_mindmap_gen = MarkdownMindmapGenerator()
                
                # Извлекаем информацию о пользователе из мета-данных
                user_info = {}
                if meta:
                    lines = meta.split('\n')
                    for line in lines:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            key = key.strip().lower()
                            value = value.strip()
                            if key == 'имя':
                                user_info['name'] = value
                            elif key == 'возраст':
                                try:
                                    user_info['age'] = int(value)
                                except:
                                    pass
                            elif key == 'город':
                                user_info['location'] = value
                
                # Генерируем mindmap в новом формате
                markdown_path, mindmap_path = markdown_mindmap_gen.generate_mindmap(
                    analysis.get('original_answers', {}), user_info
                )
                print(f"New mindmap generated: markdown={markdown_path}, png={mindmap_path}")
                
                # Если не удалось создать новую mindmap, используем старую систему
                if not mindmap_path:
                    old_mindmap_gen = MindmapGenerator()
                    user_name = user_info.get('name', 'Пользователь')
                    mindmap_path = old_mindmap_gen.generate_mindmap(analysis, user_name)
                    print(f"Fallback mindmap generated: {mindmap_path}")
                    
            except Exception as e:
                print(f"Mindmap generation failed: {e}")
                # Fallback к старой системе
                try:
                    old_mindmap_gen = MindmapGenerator() 
                    user_name = meta.split('\n')[0].replace('Имя: ', '') if meta else "Пользователь"
                    mindmap_path = old_mindmap_gen.generate_mindmap(analysis, user_name)
                    print(f"Fallback mindmap generated: {mindmap_path}")
                except Exception as fallback_e:
                    print(f"Fallback mindmap also failed: {fallback_e}")
        
        # Настраиваем Jinja2
        template_dir = os.path.join(os.path.dirname(__file__), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir))
        template = env.get_template('default.html')
        
        # Подготавливаем данные для шаблона
        template_data = {
            'title': title,
            'meta_info': meta.replace('\n', '<br/>'),
            'content': content,
            'analysis': analysis,
            'mindmap_path': mindmap_path,
            'markdown_path': markdown_path,
            'creation_date': datetime.now().strftime('%d.%m.%Y')
        }
        
        # Рендерим HTML
        html_content = template.render(**template_data)
        
        # Кодируем в UTF-8 для правильного отображения русского текста
        html_content = html_content.encode('utf-8').decode('utf-8')
        
        # Сохраняем HTML файл для отладки
        html_path = path.replace('.pdf', '.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Конфигурация для wkhtmltopdf
        options = {
            'page-size': 'A4',
            'margin-top': '0.75in',
            'margin-right': '0.75in',  
            'margin-bottom': '0.75in',
            'margin-left': '0.75in',
            'encoding': "UTF-8",
            'no-outline': None,
            'enable-local-file-access': None,
            'print-media-type': None,
            'disable-smart-shrinking': None,
        }
        
        # Попытка создать PDF с wkhtmltopdf
        try:
            # Создаем PDF из HTML
            pdfkit.from_string(html_content, path, options=options)
            print(f"PDF generated successfully: {path}")
            
        except Exception as pdf_error:
            print(f"wkhtmltopdf failed: {pdf_error}")
            # Fallback: используем weasyprint если доступен
            try:
                import weasyprint
                weasyprint.HTML(string=html_content).write_pdf(path)
                print(f"PDF generated with WeasyPrint: {path}")
            except Exception as weasy_error:
                print(f"WeasyPrint also failed: {weasy_error}")
                # Последний fallback - просто возвращаем HTML файл
                print(f"Using HTML fallback: {html_path}")
                return html_path
        
        return path
        
    except Exception as e:
        print(f"PDF generation error: {e}")
        # Простой fallback к старому методу
        return generate_simple_pdf(path, title, meta, content)


def generate_simple_pdf(path: str, title: str, meta: str, content: str):
    """Простая генерация PDF как fallback"""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib import colors
    
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, 
                           topMargin=20*mm, bottomMargin=20*mm)
    styles = getSampleStyleSheet()
    story = []

    # Заголовок
    h = styles["Heading1"] 
    h.textColor = colors.HexColor("#111111")
    story.append(Paragraph(title, h))
    story.append(Spacer(1, 8))

    # Мета информация
    s = styles["Normal"]
    story.append(Paragraph(meta.replace("\n", "<br/>"), s))
    story.append(Spacer(1, 12))

    # Контент
    pre = styles["Code"]
    story.append(Paragraph(content.replace("\n", "<br/>"), pre))

    doc.build(story)
    return path
