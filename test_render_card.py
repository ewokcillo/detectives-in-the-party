import csv
from PIL import Image, ImageDraw, ImageFont

def normalize_city(city_str):
    if not city_str:
        return "desconocido"
    city = city_str.strip().lower()
    replacements = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
        'à': 'a', 'è': 'e', 'ì': 'i', 'ò': 'o', 'ï': 'i', 'ü': 'u', 'ñ': 'n', 'ç': 'c'
    }
    for k, v in replacements.items():
        city = city.replace(k, v)
        
    if any(x in city for x in ["barcelona", "barna", "santako", "sardanola", "hospitalet", "vallirana", "vimbodi"]):
        return "barcelona"
    if any(x in city for x in ["ceuta", "septa", "cruta", "sebtaui", "cuenta"]):
        return "ceuta"
    if "madrid" in city:
        return "madrid"
    if "sevilla" in city:
        return "sevilla"
    if any(x in city for x in ["mahon", "mao", "menorca", "castell", "alaior", "binixiquer"]):
        return "menorca"
    if any(x in city for x in ["cadiz", "gadir", "rota", "chiclana"]):
        return "cadiz"
    if "santander" in city:
        return "santander"
    if "valencia" in city:
        return "valencia"
    if "malaga" in city:
        return "malaga"
    if "mallorca" in city:
        return "mallorca"
    return city

def clean_clue(clue, name, lives, met):
    clue = clue.strip()
    if len(clue) <= 1 or clue.lower() in [".", "...", "no se", "nada", "no", "ninguna", "ninguno"]:
        return f"[Misterioso agente de {lives}. ¡Pregunta por su nombre: {name}!]"
    return clue

def wrap_text(text, font, max_width):
    words = text.split(' ')
    lines = []
    current_line = []
    
    for word in words:
        if '\n' in word:
            parts = word.split('\n')
            for idx, part in enumerate(parts):
                if idx > 0:
                    lines.append(' '.join(current_line))
                    current_line = []
                current_line.append(part)
        else:
            test_line = ' '.join(current_line + [word])
            # get width of test_line
            w = font.getlength(test_line)
            if w <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    lines.append(word)
                    current_line = []
    if current_line:
        lines.append(' '.join(current_line))
        
    lines = [l for l in lines if l]
    if not lines:
        lines = [""]
    return lines

def get_best_font_and_lines(text, font_path, max_width, max_height, max_font_size=32, min_font_size=12, line_spacing=1.2):
    for font_size in range(max_font_size, min_font_size - 1, -1):
        font = ImageFont.truetype(font_path, font_size)
        lines = wrap_text(text, font, max_width)
        
        total_height = 0
        line_heights = []
        for line in lines:
            bbox = font.getbbox(line)
            h = bbox[3] - bbox[1] if bbox else font_size
            line_heights.append(h)
            
        total_height = sum(line_heights) + int((len(lines) - 1) * font_size * (line_spacing - 1))
        
        if total_height <= max_height:
            return font, lines, total_height, font_size
            
    # Smallest font fallback
    font = ImageFont.truetype(font_path, min_font_size)
    lines = wrap_text(text, font, max_width)
    return font, lines, max_height, min_font_size

def test_draw():
    # Load fonts
    font_bold_path = "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf"
    font_reg_path = "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf"
    
    # Simple mock data
    player = {
        'name': 'Josep Maria Fullola',
        'lives': 'Barcelona',
        'met': 'Maó',
        'clue': 'Fuí profe de Prehistoria de su madre en la universidad'
    }
    target = {
        'name': 'Apoli',
        'lives': 'Malaga',
        'met': 'Sevilla',
        'clue': 'Diego cagó en el salón de nuestra casa donde viviamos de estudiantes. Lo hizo en dos ocasiones delante de mis invitados a mi cumpleaños. Lo hizo un año y como fué muy gracioso, al año siguiente repitió la hazaña'
    }
    
    # Process clues
    p_clue = clean_clue(player['clue'], player['name'], player['lives'], player['met'])
    t_clue = clean_clue(target['clue'], target['name'], target['lives'], target['met'])
    
    # Load background image
    card_img = Image.open("front.JPG").convert("RGB")
    draw = ImageDraw.Draw(card_img)
    
    # Colors
    color_black = (0, 0, 0)
    color_red = (150, 10, 10)
    
    # DRAW PLAYER NAME
    # Scale name font if it's too wide
    name_font_size = 40
    name_font = ImageFont.truetype(font_bold_path, name_font_size)
    while name_font.getlength(player['name']) > 580 and name_font_size > 20:
        name_font_size -= 2
        name_font = ImageFont.truetype(font_bold_path, name_font_size)
        
    draw.text((366, 80), player['name'], font=name_font, fill=color_black, anchor="mt")
    
    # DRAW PLAYER CLUE
    p_font, p_lines, p_height, p_size = get_best_font_and_lines(
        p_clue, font_reg_path, max_width=580, max_height=280, max_font_size=28, min_font_size=14
    )
    
    # Vertically center the clue text in the top half: top is 150, bottom is 460
    top_y = 150
    bottom_y = 460
    usable_height = bottom_y - top_y
    start_y = top_y + (usable_height - p_height) // 2
    
    curr_y = start_y
    for line in p_lines:
        draw.text((366, curr_y), line, font=p_font, fill=color_black, anchor="mt")
        bbox = p_font.getbbox(line)
        h = bbox[3] - bbox[1] if bbox else p_size
        curr_y += h + int(p_size * 0.2)
        
    # DRAW TARGET SECTOR
    # Title
    title_font = ImageFont.truetype(font_bold_path, 24)
    draw.text((366, 640), "TU OBJETIVO SE DEFINE COMO:", font=title_font, fill=color_red, anchor="mt")
    
    # Target Clue
    t_font, t_lines, t_height, t_size = get_best_font_and_lines(
        t_clue, font_reg_path, max_width=580, max_height=320, max_font_size=24, min_font_size=12
    )
    
    # Vertically center in the bottom half: top is 690, bottom is 1040
    top_y = 690
    bottom_y = 1040
    usable_height = bottom_y - top_y
    start_y = top_y + (usable_height - t_height) // 2
    
    curr_y = start_y
    for line in t_lines:
        draw.text((366, curr_y), line, font=t_font, fill=color_black, anchor="mt")
        bbox = t_font.getbbox(line)
        h = bbox[3] - bbox[1] if bbox else t_size
        curr_y += h + int(t_size * 0.2)
        
    # Save the card
    card_img.save("test_card.png")
    print("Saved test_card.png successfully!")

if __name__ == "__main__":
    test_draw()
