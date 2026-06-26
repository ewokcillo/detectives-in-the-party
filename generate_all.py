import csv
import random
import os
from PIL import Image, ImageDraw, ImageFont

# -----------------------------------------------------------------------------
# 1. CITY NORMALIZATION AND CLUE CLEANING
# -----------------------------------------------------------------------------

def normalize_city(city_str):
    """
    Standardizes city names to group nearby areas and ignore typos,
    allowing us to prevent people from the same social circle/city
    from directly hunting each other.
    """
    if not city_str:
        return "desconocido"
    city = city_str.strip().lower()
    
    # Remove accents/diacritics for easier matching
    replacements = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
        'à': 'a', 'è': 'e', 'ì': 'i', 'ò': 'o', 'ï': 'i', 'ü': 'u', 'ñ': 'n', 'ç': 'c'
    }
    for k, v in replacements.items():
        city = city.replace(k, v)
        
    # Standardize Barcelona and surroundings (Catalunya)
    if any(x in city for x in ["barcelona", "barna", "santako", "sardanola", "hospitalet", "vallirana", "vimbodi"]):
        return "barcelona"
        
    # Standardize Ceuta and spelling/language variations
    if any(x in city for x in ["ceuta", "septa", "cruta", "sebtaui", "cuenta"]):
        return "ceuta"
        
    # Standardize Madrid
    if "madrid" in city:
        return "madrid"
        
    # Standardize Sevilla
    if "sevilla" in city:
        return "sevilla"
        
    # Standardize Menorca / Mahón / surroundings
    if any(x in city for x in ["mahon", "mao", "menorca", "castell", "alaior", "binixiquer"]):
        return "menorca"
        
    # Standardize Cádiz / Rota / Chiclana (Andalucía Coast)
    if any(x in city for x in ["cadiz", "gadir", "rota", "chiclana"]):
        return "cadiz"
        
    # Standardize others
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
    """
    Returns a valid clue. If a participant left their clue empty, used a dot '.',
    or typed a placeholder, we generate a funny but helpful fallback so the game
    remains completely playable.
    """
    clue = clue.strip()
    # Remove wrapping quotes if any
    if clue.startswith('"') and clue.endswith('"'):
        clue = clue[1:-1].strip()
    
    # Check for empty, dot, or placeholder clues
    if len(clue) <= 1 or clue.lower() in [".", "...", "no se", "nada", "no", "ninguna", "ninguno"]:
        return f"[Misterioso agente de {lives} que conoció a los novios en {met}. ¡Pregúntale por su nombre: {name}!]"
    return clue

# -----------------------------------------------------------------------------
# 2. CIRCULAR LINKED LIST CYCLE SOLVER (ALGORITHM)
# -----------------------------------------------------------------------------

def get_violations(path, players):
    """
    Counts how many direct connections violate the constraints:
    - Hunter and Victim live in the same normalized city.
    - Hunter and Victim met the couple in the same normalized city.
    """
    n = len(path)
    violations = 0
    for i in range(n):
        p1 = players[path[i]]
        p2 = players[path[(i + 1) % n]]
        if p1['norm_lives'] == p2['norm_lives']:
            violations += 1
        if p1['norm_met'] == p2['norm_met']:
            violations += 1
    return violations

def solve_greedy_restarts(players, max_attempts=5000):
    """
    A randomized constructive greedy search with restarts.
    Very fast and highly effective for finding a perfect circular path
    for constraints of this density.
    """
    n = len(players)
    for attempt in range(max_attempts):
        path = []
        available = set(range(n))
        
        # Start with a random player
        curr = random.choice(list(available))
        path.append(curr)
        available.remove(curr)
        
        success = True
        while available:
            curr_player = players[curr]
            candidates = []
            for node in available:
                p = players[node]
                if (p['norm_lives'] != curr_player['norm_lives'] and 
                    p['norm_met'] != curr_player['norm_met']):
                    candidates.append(node)
                    
            if not candidates:
                success = False
                break
                
            # Choose a random valid candidate
            nxt = random.choice(candidates)
            path.append(nxt)
            available.remove(nxt)
            curr = nxt
            
        if success:
            # Check closing edge of the cycle (last -> first)
            first = players[path[0]]
            last = players[path[-1]]
            if (last['norm_lives'] != first['norm_lives'] and 
                last['norm_met'] != first['norm_met']):
                print(f"[Solver] Greedy restarts found a conflict-free cycle on attempt {attempt}!")
                return path
                
    return None

def solve_simulated_annealing(players):
    """
    Fallback optimization solver (Simulated Annealing) if greedy constructive search
    cannot find a 100% conflict-free path. Minimizes city violations.
    """
    import math
    n = len(players)
    path = list(range(n))
    random.shuffle(path)
    
    current_violations = get_violations(path, players)
    if current_violations == 0:
        return path
        
    best_path = list(path)
    best_violations = current_violations
    
    temp = 100.0
    cooling_rate = 0.9995
    min_temp = 0.0001
    
    steps = 0
    while temp > min_temp and best_violations > 0:
        steps += 1
        i, j = random.sample(range(n), 2)
        
        # Swap and test
        path[i], path[j] = path[j], path[i]
        new_violations = get_violations(path, players)
        delta = new_violations - current_violations
        
        if delta < 0 or (temp > 0 and random.random() < math.exp(-delta / temp)):
            current_violations = new_violations
            if current_violations < best_violations:
                best_path = list(path)
                best_violations = current_violations
        else:
            # Revert swap
            path[i], path[j] = path[j], path[i]
            
        temp *= cooling_rate
        
    print(f"[Solver] Simulated Annealing finished in {steps} steps. Best violations: {best_violations}")
    if best_violations == 0:
        return best_path
    return best_path  # Return best effort if non-zero, but we expect zero!

# -----------------------------------------------------------------------------
# 3. TEXT WRAPPING & CARD RENDERING (PILLOW)
# -----------------------------------------------------------------------------

def wrap_text(text, font, max_width):
    """
    Wraps text into lines that do not exceed max_width when rendered using font.
    """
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
    return lines if lines else [""]

def get_best_font_and_lines(text, font_path, max_width, max_height, max_font_size, min_font_size, line_spacing=1.15):
    """
    Iteratively finds the largest font size (between max and min) that allows the
    wrapped text to fit completely within the specified bounding box.
    """
    for font_size in range(max_font_size, min_font_size - 1, -1):
        font = ImageFont.truetype(font_path, font_size)
        lines = wrap_text(text, font, max_width)
        
        # Compute total height of wrapped lines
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

def render_card(player, victim, font_bold_path, font_reg_path):
    """
    Renders a single card:
    - Background: front.JPG
    - Top half: Player's Name & Player's Own Clue
    - Central Divider: D20 graphic (already in background)
    - Bottom half: "TU OBJETIVO" label & Victim's Clue
    """
    card_img = Image.open("front.JPG").convert("RGB")
    draw = ImageDraw.Draw(card_img)
    
    color_black = (0, 0, 0)
    color_crimson = (150, 10, 10) # Elegant dark red for the mystery/cult vibe!
    
    # 1. DRAW PLAYER'S NAME
    name_text = player['name']
    name_font_size = 38
    name_font = ImageFont.truetype(font_bold_path, name_font_size)
    
    # Shrink name if it's too long
    while name_font.getlength(name_text) > 580 and name_font_size > 20:
        name_font_size -= 2
        name_font = ImageFont.truetype(font_bold_path, name_font_size)
        
    # Draw player name at y = 80
    draw.text((366, 80), name_text, font=name_font, fill=color_black, anchor="mt")
    
    # 2. DRAW PLAYER'S OWN CLUE (TOP HALF)
    p_clue = player['clue_clean']
    p_font, p_lines, p_height, p_size = get_best_font_and_lines(
        p_clue, font_reg_path, max_width=580, max_height=260, max_font_size=26, min_font_size=13
    )
    
    # Vertical centering in top half (y: 150 to 470)
    top_y = 150
    bottom_y = 470
    usable_height_top = bottom_y - top_y
    start_y_top = top_y + (usable_height_top - p_height) // 2
    
    curr_y = start_y_top
    for line in p_lines:
        draw.text((366, curr_y), line, font=p_font, fill=color_black, anchor="mt")
        bbox = p_font.getbbox(line)
        h = bbox[3] - bbox[1] if bbox else p_size
        curr_y += h + int(p_size * 0.15)
        
    # 3. DRAW "LA PISTA PARA ENCONTRAR A TU OBJETIVO ES:" LABEL
    # We shift this slightly down (y=670 instead of y=640) to prevent crowding below the center D20.
    title_text = "LA PISTA PARA ENCONTRAR A TU OBJETIVO ES:"
    title_font_size = 22
    title_font = ImageFont.truetype(font_bold_path, title_font_size)
    while title_font.getlength(title_text) > 580 and title_font_size > 14:
        title_font_size -= 1
        title_font = ImageFont.truetype(font_bold_path, title_font_size)

    draw.text((366, 670), title_text, font=title_font, fill=color_crimson, anchor="mt")

    # 4. DRAW VICTIM'S CLUE (BOTTOM HALF)
    v_clue = victim['clue_clean']
    # We reduce max_height to 300 to accommodate the lower title starting position and keep a nice balance.
    v_font, v_lines, v_height, v_size = get_best_font_and_lines(
        v_clue, font_reg_path, max_width=580, max_height=300, max_font_size=24, min_font_size=12
    )

    # Vertical centering in bottom half (y: 715 to 1050)
    top_y_bottom = 715
    bottom_y_bottom = 1050
    usable_height_bottom = bottom_y_bottom - top_y_bottom
    start_y_bottom = top_y_bottom + (usable_height_bottom - v_height) // 2
    
    curr_y = start_y_bottom
    for line in v_lines:
        draw.text((366, curr_y), line, font=v_font, fill=color_black, anchor="mt")
        bbox = v_font.getbbox(line)
        h = bbox[3] - bbox[1] if bbox else v_size
        curr_y += h + int(v_size * 0.15)
        
    return card_img

# -----------------------------------------------------------------------------
# 4. DIN A4 SHEET LAYOUT COMPOSITION
# -----------------------------------------------------------------------------

def compose_a4_page(cards_list, back_img=None):
    """
    Creates a DIN A4 sheet (2480 x 3508 pixels at 300 DPI).
    Places up to 9 cards in a 3x3 grid perfectly centered on the page.
    If back_img is provided, it populates the page with 9 card backs.
    """
    # Create white canvas
    canvas = Image.new("RGB", (2480, 3508), (255, 255, 255))
    
    # Margins and dimensions
    w_card = 732
    h_card = 1122
    
    left_margin = 142  # (2480 - 3 * 732) / 2
    top_margin = 71    # (3508 - 3 * 1122) / 2
    
    for idx in range(9):
        if idx >= len(cards_list) and back_img is None:
            break
            
        row = idx // 3
        col = idx % 3
        
        x = left_margin + col * w_card
        y = top_margin + row * h_card
        
        if back_img is not None:
            # Place identical back background
            canvas.paste(back_img, (x, y))
        else:
            # Place the specific front card
            canvas.paste(cards_list[idx], (x, y))
            
    return canvas

# -----------------------------------------------------------------------------
# 5. MAIN ORCHESTRATION PIPELINE
# -----------------------------------------------------------------------------

def generate_all():
    print("=========================================================")
    print("       DIRECCIONES DEL NECRONOMICÓN - GENERADOR DE ESPIAS")
    print("=========================================================")
    
    # Paths to files
    csv_path = "datos.csv"
    front_bg_path = "front.JPG"
    back_bg_path = "back.JPG"
    
    # Verify assets
    for path in [csv_path, front_bg_path, back_bg_path]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Error: Faltan recursos esenciales del juego ({path})")
            
    # Load fonts
    font_bold_path = "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf"
    font_reg_path = "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf"
    
    # Load CSV data
    print("[1/5] Cargando registros de datos.csv...")
    players = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            name = row.get("Tu Nombre", "").strip()
            lives = row.get("En que ciudad vives?", "").strip()
            met = row.get("En que ciudad conociste al novio/a?", "").strip()
            clue = row.get("Dinos algo sobre ti que sea digno de mencion", "").strip()
            
            # Clean clues and calculate normalized cities
            norm_lives = normalize_city(lives)
            norm_met = normalize_city(met)
            clue_clean = clean_clue(clue, name, lives, met)
            
            players.append({
                'csv_id': i,
                'name': name,
                'lives': lives,
                'met': met,
                'clue_raw': clue,
                'clue_clean': clue_clean,
                'norm_lives': norm_lives,
                'norm_met': norm_met
            })
            
    n_players = len(players)
    print(f"      Total de agentes cargados: {n_players}")
    
    # Run loop solver
    print("[2/5] Calculando red circular de contraespionaje (lista enlazada)...")
    cycle = solve_greedy_restarts(players)
    if cycle is None:
        print("      * El algoritmo greedy no encontró un ciclo perfecto. Usando Simulated Annealing...")
        cycle = solve_simulated_annealing(players)
        
    # Verify cycle properties
    violations = get_violations(cycle, players)
    print(f"      Ciclo generado con éxito. Violaciones de cercanía: {violations}")
    
    # Save solution log
    print("[3/5] Generando el registro de soluciones del director del juego (juego_espias_solucion.txt)...")
    with open("juego_espias_solucion.txt", "w", encoding="utf-8") as sol_f:
        sol_f.write("=========================================================================\n")
        sol_f.write("               REGISTRO CONFIDENCIAL DE LA RED DE ESPIAS\n")
        sol_f.write("                       Boda de María & Diego\n")
        sol_f.write("=========================================================================\n\n")
        sol_f.write("Este documento contiene el orden exacto de los objetivos del juego.\n")
        sol_f.write("Úsalo durante el banquete para verificar el estado de la red o resolver disputas.\n")
        sol_f.write("Para ganar, un espía debe encontrar a 10 personas consecutivas de la cadena.\n\n")
        sol_f.write(f"Número total de agentes: {n_players}\n")
        sol_f.write(f"Violaciones de restricciones de ciudad: {violations} (Ideal: 0)\n\n")
        sol_f.write("CADENA COMPLETA DE OBJETIVOS (Círculo cerrado):\n")
        sol_f.write("-" * 73 + "\n")
        
        for idx in range(n_players):
            curr_p = players[cycle[idx]]
            next_p = players[cycle[(idx + 1) % n_players]]
            sol_f.write(f"[{idx+1:02d}] {curr_p['name']} (vibe: {curr_p['lives']}, conoció: {curr_p['met']})\n")
            sol_f.write(f"     -> Busca a: {next_p['name']} con la pista: \"{next_p['clue_clean']}\"\n\n")
            
        sol_f.write("\n" + "=" * 73 + "\n")
        sol_f.write("                       ¡SUERTE A LOS CONTRAYENTES!\n")
        sol_f.write("=========================================================================\n")
        
    # Render individual cards
    print("[4/5] Renderizando y maquetando las cartas de juego individuales...")
    rendered_cards = []
    for idx in range(n_players):
        curr_p = players[cycle[idx]]
        next_p = players[cycle[(idx + 1) % n_players]]
        card_img = render_card(curr_p, next_p, font_bold_path, font_reg_path)
        rendered_cards.append(card_img)
        
    # Generate A4 front and back pages
    print("[5/5] Componiendo hojas DIN A4 y compilando archivos PDF...")
    
    # Calculate pages needed
    n_pages = (n_players + 8) // 9
    print(f"      Se generarán {n_pages} páginas de impresión (con 9 cartas cada una).")
    
    front_pages_images = []
    back_pages_images = []
    
    # Load back image for tiling
    back_bg = Image.open(back_bg_path).convert("RGB")
    
    # Compose each front A4 sheet and the corresponding back sheet
    for p_idx in range(n_pages):
        # Slice the 9 cards for this page
        start = p_idx * 9
        end = min(start + 9, n_players)
        page_cards = rendered_cards[start:end]
        
        # Compose front page
        front_sheet = compose_a4_page(page_cards)
        front_pages_images.append(front_sheet)
        
        # Compose back page (all 9 card backs, perfectly centered)
        back_sheet = compose_a4_page([], back_img=back_bg)
        back_pages_images.append(back_sheet)
        
    # BUILD PDFS
    # 1. Duplex interleaved PDF (Front, Back, Front, Back...)
    interleaved_images = []
    for f_page, b_page in zip(front_pages_images, back_pages_images):
        interleaved_images.append(f_page)
        interleaved_images.append(b_page)
        
    interleaved_images[0].save(
        "juego_espias_duplex.pdf",
        "PDF",
        resolution=300.0,
        save_all=True,
        append_images=interleaved_images[1:]
    )
    
    # 2. Fronts-only PDF
    front_pages_images[0].save(
        "juego_espias_fronts.pdf",
        "PDF",
        resolution=300.0,
        save_all=True,
        append_images=front_pages_images[1:]
    )
    
    # 3. Single Back Page (high-res PNG for printing house or manual duplex)
    # Also save as a multi-page PDF matching page count if they want that
    back_pages_images[0].save(
        "juego_espias_backs.pdf",
        "PDF",
        resolution=300.0,
        save_all=True,
        append_images=back_pages_images[1:]
    )
    
    # Also save one copy as a high-res image
    back_pages_images[0].save("juego_espias_back_page_template.png")
    
    print("\n=========================================================")
    print("      ¡PROCESO COMPLETADO DE MANERA ESPECTACULAR!")
    print("=========================================================")
    print("Archivos generados en tu carpeta:")
    print("  1. juego_espias_duplex.pdf      <- PDF INTERCALADO (Frente, Detrás...)")
    print("                                      ¡Ideal para impresoras de doble cara auto!")
    print("  2. juego_espias_fronts.pdf      <- PDF de solo los FRENTES de las cartas.")
    print("  3. juego_espias_backs.pdf       <- PDF de solo los REVERSOS de las cartas.")
    print("  4. juego_espias_solucion.txt    <- Solucionario completo para los novios.")
    print("  5. juego_espias_back_page_template.png <- Imagen individual del reverso en A4.")
    print("=========================================================")

if __name__ == "__main__":
    generate_all()
