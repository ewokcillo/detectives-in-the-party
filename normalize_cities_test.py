import csv
import re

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
    if any(x in city for x in ["ceuta", "septa", "cruta"]):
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

def test():
    filepath = "datos.csv"
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        
    vives_map = {}
    conocio_map = {}
    
    for row in rows:
        v = row.get("En que ciudad vives?", "")
        c = row.get("En que ciudad conociste al novio/a?", "")
        v_norm = normalize_city(v)
        c_norm = normalize_city(c)
        vives_map[v] = v_norm
        conocio_map[c] = c_norm
        
    print("RESIDENCE CITIES NORMALIZATION:")
    for k, v in sorted(vives_map.items()):
        print(f"  {k:40} -> {v}")
        
    print("\nMEETING CITIES NORMALIZATION:")
    for k, v in sorted(conocio_map.items()):
        print(f"  {k:40} -> {v}")

if __name__ == "__main__":
    test()
