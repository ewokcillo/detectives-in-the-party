import csv
import random

def normalize_city(city_str):
    if not city_str:
        return "desconocido"
    city = city_str.strip().lower()
    
    # Remove accents
    replacements = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
        'à': 'a', 'è': 'e', 'ì': 'i', 'ò': 'o', 'ò': 'o',
        'ï': 'i', 'ü': 'u', 'ñ': 'n', 'ç': 'c'
    }
    for k, v in replacements.items():
        city = city.replace(k, v)
        
    # Standardize specific groups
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

def build_cycle(players):
    n = len(players)
    indices = list(range(n))
    
    # Simple backtracking with randomized candidate order
    def dfs(current_idx, path, visited):
        if len(path) == n:
            # Check the closing edge from last to first
            first = players[path[0]]
            last = players[path[-1]]
            if (last['norm_lives'] != first['norm_lives'] and 
                last['norm_met'] != first['norm_met']):
                return path
            return None
            
        current_player = players[current_idx]
        
        # Get candidates
        candidates = []
        for i in range(n):
            if i not in visited:
                p = players[i]
                if (p['norm_lives'] != current_player['norm_lives'] and 
                    p['norm_met'] != current_player['norm_met']):
                    candidates.append(i)
                    
        # Shuffle candidates to get a different cycle each time
        random.shuffle(candidates)
        
        for cand in candidates:
            visited.add(cand)
            path.append(cand)
            res = dfs(cand, path, visited)
            if res is not None:
                return res
            path.pop()
            visited.remove(cand)
            
        return None

    # Let's try starting from different random nodes to make it fast and varied
    start_nodes = list(range(n))
    random.shuffle(start_nodes)
    for start_node in start_nodes:
        visited = {start_node}
        path = [start_node]
        cycle = dfs(start_node, path, visited)
        if cycle is not None:
            return cycle
            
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
        
    cycle = build_cycle(players)
    if cycle is None:
        print("COULD NOT FIND A PERFECT CYCLE!")
    else:
        print(f"FOUND PERFECT CYCLE of length {len(cycle)}!")
        # Let's verify and display the cycle
        for idx in range(len(cycle)):
            p1 = players[cycle[idx]]
            p2 = players[cycle[(idx + 1) % len(cycle)]]
            # Check constraints
            assert p1['norm_lives'] != p2['norm_lives'], f"Lives city conflict: {p1['name']} ({p1['lives']}) -> {p2['name']} ({p2['lives']})"
            assert p1['norm_met'] != p2['norm_met'], f"Met city conflict: {p1['name']} ({p1['met']}) -> {p2['name']} ({p2['met']})"
            
        print("\nVerification successful: Zero conflicts!")
        print("\nCycle example (first 10 connections):")
        for idx in range(10):
            p1 = players[cycle[idx]]
            p2 = players[cycle[(idx + 1) % len(cycle)]]
            print(f"  {p1['name']} (Lives: {p1['norm_lives']}, Met: {p1['norm_met']}) -> {p2['name']} (Lives: {p2['norm_lives']}, Met: {p2['norm_met']})")

if __name__ == "__main__":
    test()
