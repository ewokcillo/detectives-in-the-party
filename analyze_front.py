from PIL import Image

def analyze_front():
    im = Image.open("front.JPG")
    width, height = im.size
    print(f"Image size: {width}x{height}")
    
    # Let's scan the middle vertical line (x = width // 2)
    # and print any pixels that are very dark (e.g. RGB sum < 100)
    mid_x = width // 2
    dark_y_ranges = []
    current_range = None
    
    for y in range(height):
        r, g, b = im.getpixel((mid_x, y))
        is_dark = (r + g + b) < 100
        if is_dark:
            if current_range is None:
                current_range = [y, y]
            else:
                current_range[1] = y
        else:
            if current_range is not None:
                dark_y_ranges.append(current_range)
                current_range = None
    if current_range is not None:
        dark_y_ranges.append(current_range)
        
    print("Dark pixel ranges along the vertical midline:")
    for r in dark_y_ranges:
        print(f"  y = {r[0]} to {r[1]} (height: {r[1] - r[0] + 1} px)")

if __name__ == "__main__":
    analyze_front()
