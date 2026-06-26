import csv
from collections import Counter

def clean_string(s):
    if not s:
        return ""
    return s.strip()

def analyze():
    filepath = "datos.csv"
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    print(f"Total rows: {len(rows)}")
    
    names = []
    lives_in = []
    met_in = []
    clues = []
    participation = []
    
    for i, row in enumerate(rows):
        name = clean_string(row.get("Tu Nombre", ""))
        live = clean_string(row.get("En que ciudad vives?", ""))
        met = clean_string(row.get("En que ciudad conociste al novio/a?", ""))
        clue = clean_string(row.get("Dinos algo sobre ti que sea digno de mencion", ""))
        part = clean_string(row.get("Como te apetece participar en la dinamica?", ""))
        
        names.append(name)
        lives_in.append(live)
        met_in.append(met)
        clues.append(clue)
        participation.append(part)
        
        # Check for missing crucial fields
        if not name:
            print(f"Row {i} has empty Name!")
        if not clue:
            print(f"Row {i} ({name}) has empty Clue!")
            
    # Counts
    print("\nParticipation preferences:")
    for k, v in Counter(participation).items():
        print(f"  {k}: {v}")
        
    print("\nMost common cities of residence:")
    for k, v in Counter(lives_in).most_common(10):
        print(f"  {k}: {v}")
        
    print("\nMost common cities of meeting:")
    for k, v in Counter(met_in).most_common(10):
        print(f"  {k}: {v}")
        
    # Check duplicate names
    dup_names = [k for k, v in Counter(names).items() if v > 1]
    if dup_names:
        print(f"\nDuplicate names found: {dup_names}")
    else:
        print("\nNo duplicate names.")

if __name__ == "__main__":
    analyze()
