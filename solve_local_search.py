import csv
import random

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

def get_violations(path, players):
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

def solve_simulated_annealing(players):
    n = len(players)
    # Start with a random permutation
    path = list(range(n))
    random.shuffle(path)
    
    current_violations = get_violations(path, players)
    if current_violations == 0:
        return path
        
    best_path = list(path)
    best_violations = current_violations
    
    # Annealing schedule
    temp = 100.0
    cooling_rate = 0.9995
    min_temp = 0.0001
    
    steps = 0
    while temp > min_temp and best_violations > 0:
        steps += 1
        # Propose a neighbor by swapping two random elements
        i, j = random.sample(range(n), 2)
        
        # Calculate new violations if we swap path[i] and path[j]
        # We can just swap them, evaluate, and swap back if rejected
        path[i], path[j] = path[j], path[i]
        new_violations = get_violations(path, players)
        
        delta = new_violations - current_violations
        
        # Accept if it's better, or with Boltzmann probability if worse
        import math
        if delta < 0 or (temp > 0 and random.random() < math.exp(-delta / temp)):
            current_violations = new_violations
            if current_violations < best_violations:
                best_path = list(path)
                best_violations = current_violations
                # print(f"Step {steps}: Found new best with {best_violations} violations (temp={temp:.2f})")
        else:
            # Reject: swap back
            path[i], path[j] = path[j], path[i]
            
        temp *= cooling_rate
        
    print(f"Annealing finished in {steps} steps. Best violations: {best_violations}")
    if best_violations == 0:
        return best_path
    return None

def solve_greedy_restarts(players, max_attempts=5000):
    n = len(players)
    
    for attempt in range(max_attempts):
        path = []
        available = set(range(n))
        
        # Choose a random starting node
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
                
            # Pick a random valid candidate
            nxt = random.choice(candidates)
            path.append(nxt)
            available.remove(nxt)
            curr = nxt
            
        if success:
            # Check last to first connection
            first = players[path[0]]
            last = players[path[-1]]
            if (last['norm_lives'] != first['norm_lives'] and 
                last['norm_met'] != first['norm_met']):
                print(f"Greedy restarts found perfect cycle on attempt {attempt}!")
                return path
                
    return None

def test():
    filepath = "datos.csv"
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        
    players = []
    for i, row in enumerate(rows):
        players.append({
            'id': i,
            'name': row.get("Tu Nombre", "").strip(),
            'lives': row.get("En que ciudad vives?", "").strip(),
            'met': row.get("En que ciudad conociste al novio/a?", "").strip(),
            'clue': row.get("Dinos algo sobre ti que sea digno de mencion", "").strip(),
            'norm_lives': normalize_city(row.get("En que ciudad vives?", "")),
            'norm_met': normalize_city(row.get("En que ciudad conociste al novio/a?", ""))
        })
        
    print("Trying Greedy with restarts...")
    cycle = solve_greedy_restarts(players)
    if cycle is None:
        print("Greedy with restarts failed. Trying Simulated Annealing...")
        cycle = solve_simulated_annealing(players)
        
    if cycle is not None:
        print(f"SUCCESS! Cycle of length {len(cycle)} found.")
        # Verify
        violations = get_violations(cycle, players)
        print(f"Violations in final cycle: {violations}")
        if violations == 0:
            for idx in range(10):
                p1 = players[cycle[idx]]
                p2 = players[cycle[(idx + 1) % len(cycle)]]
                print(f"  {p1['name']} (Lives: {p1['norm_lives']}, Met: {p1['norm_met']}) -> {p2['name']} (Lives: {p2['norm_lives']}, Met: {p2['norm_met']})")
    else:
        print("FAILED TO FIND ANY CYCLE!")

if __name__ == "__main__":
    test()
