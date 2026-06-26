from PIL import Image

def analyze_borders():
    im = Image.open("front.JPG")
    width, height = im.size
    
    # Let's scan horizontally at y = 200
    y_test = 200
    dark_x_ranges = []
    current_range = None
    
    for x in range(width):
        r, g, b = im.getpixel((x, y_test))
        is_dark = (r + g + b) < 100
        if is_dark:
            if current_range is None:
                current_range = [x, x]
            else:
                current_range[1] = x
        else:
            if current_range is not None:
                dark_x_ranges.append(current_range)
                current_range = None
    if current_range is not None:
        dark_x_ranges.append(current_range)
        
    print(f"Dark pixel ranges horizontally at y = {y_test}:")
    for r in dark_x_ranges:
        print(f"  x = {r[0]} to {r[1]} (width: {r[1] - r[0] + 1} px)")

if __name__ == "__main__":
    analyze_borders()
