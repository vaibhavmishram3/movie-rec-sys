from PIL import Image, ImageDraw, ImageFont
import os

def create_fallback_image():
    # standard poster size: 500 x 750
    w, h = 500, 750
    image = Image.new("RGB", (w, h), "#1e1e24")
    draw = ImageDraw.Draw(image)
    
    # Draw a stylish border
    draw.rectangle([15, 15, w - 15, h - 15], outline="#3f3f46", width=2)
    
    # Try to write text
    # We can try to load a default font or a system font
    text = "NO POSTER"
    subtext = "AVAILABLE"
    
    try:
        # standard Windows fonts
        font_paths = [
            "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\segoeui.ttf",
            "C:\\Windows\\Fonts\\tahoma.ttf"
        ]
        font = None
        for p in font_paths:
            if os.path.exists(p):
                font = ImageFont.truetype(p, 36)
                sub_font = ImageFont.truetype(p, 20)
                break
        if font is None:
            font = ImageFont.load_default()
            sub_font = ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
        
    # Get text width and height to center it
    try:
        # pillow 10+ uses getbbox
        l, t, r, b = draw.textbbox((0, 0), text, font=font)
        tw, th = r - l, b - t
        l2, t2, r2, b2 = draw.textbbox((0, 0), subtext, font=sub_font)
        t_sub_w, t_sub_h = r2 - l2, b2 - t2
    except AttributeError:
        # older pillow versions
        tw, th = draw.textsize(text, font=font)
        t_sub_w, t_sub_h = draw.textsize(subtext, font=sub_font)
        
    # draw a stylized movie clapperboard icon outline in center
    icon_y = h // 2 - 100
    draw.rectangle([w // 2 - 40, icon_y, w // 2 + 40, icon_y + 60], outline="#a1a1aa", width=3)
    draw.line([w // 2 - 40, icon_y + 15, w // 2 + 40, icon_y + 15], fill="#a1a1aa", width=3)
    
    # draw text
    draw.text(((w - tw) // 2, h // 2 + 20), text, fill="#f4f4f5", font=font)
    draw.text(((w - t_sub_w) // 2, h // 2 + 70), subtext, fill="#71717a", font=sub_font)
    
    # save to data folder
    os.makedirs("data", exist_ok=True)
    image.save("data/no_poster.png")
    print("Fallback image created successfully at data/no_poster.png")

if __name__ == "__main__":
    create_fallback_image()
