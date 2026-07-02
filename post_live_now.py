import os
import sys
import json
import time
import datetime
import urllib.request
from PIL import Image, ImageDraw, ImageFont

from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Configurations
USERNAME = os.getenv("INSTAGRAM_USERNAME", "ai_prabodha")
PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "AIprabodha@1234")
SESSION_FILE = "session_instagram.json"
IMAGE_PATH = "openai_stake_post.jpg"

def log(msg):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {msg}")

def download_file(url, save_path):
    log(f"Downloading from {url}...")
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            with open(save_path, "wb") as f:
                f.write(resp.read())
        log("Download complete.")
        return True
    except Exception as e:
        log(f"Download failed: {e}")
        return False

def render_image():
    log("Rendering post image using Pillow...")
    width, height = 1080, 1080
    image = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)

    # 1. Background Cover Photo (Sam Altman / Tech Image)
    bg_path = "sam_altman.jpg"
    bg_loaded = False
    
    if os.path.exists(bg_path):
        try:
            bg = Image.open(bg_path).convert("RGBA")
            # Center crop to 1080x780
            bg_ratio = bg.width / bg.height
            target_ratio = 1080 / 780
            if bg_ratio > target_ratio:
                new_width = int(780 * bg_ratio)
                bg_resized = bg.resize((new_width, 780), Image.Resampling.LANCZOS)
                x_offset = (new_width - 1080) // 2
                bg_cropped = bg_resized.crop((x_offset, 0, x_offset + 1080, 780))
            else:
                new_height = int(1080 / bg_ratio)
                bg_resized = bg.resize((1080, new_height), Image.Resampling.LANCZOS)
                y_offset = (new_height - 780) // 2
                bg_cropped = bg_resized.crop((0, y_offset, 1080, y_offset + 780))
            image.paste(bg_cropped, (0, 0), bg_cropped)
            bg_loaded = True
        except Exception as e:
            log(f"Error loading Sam Altman photo: {e}")
            
    if not bg_loaded:
        log("Using abstract tech background...")
        # Fallback premium gradient background
        for r in range(400, 0, -2):
            alpha = int((1 - (r / 400)) * 70)
            draw.ellipse([width - r, -r, width + r, r], fill=(124, 92, 255, alpha))
        for r in range(400, 0, -2):
            alpha = int((1 - (r / 400)) * 50)
            draw.ellipse([-r, 780 - r, r, 780 + r], fill=(0, 224, 176, alpha))
        grid_color = (255, 255, 255, 12)
        for x in range(0, width, 60):
            draw.line([(x, 0), (x, 780)], fill=grid_color, width=1)
        for y in range(0, 780, 60):
            draw.line([(0, y), (width, y)], fill=grid_color, width=1)

    # Apply vignette overlay
    vignette = Image.new("RGBA", (1080, 780))
    v_draw = ImageDraw.Draw(vignette)
    for y in range(780):
        alpha = int((y / 780) ** 3 * 120)
        v_draw.line([(0, y), (1080, y)], fill=(0, 0, 0, alpha))
    image.paste(vignette, (0, 0), vignette)

    # 2. Draw Circular Logo Badge (OpenAI logo)
    logo_path = "openai_logo.png"
    logo_loaded = False
    
    if os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path).convert("RGBA")
            badge_size = 110
            # Scale logo keeping aspect ratio to fit inside badge
            logo.thumbnail((int(badge_size * 0.7), int(badge_size * 0.7)), Image.Resampling.LANCZOS)
            
            badge_canvas = Image.new("RGBA", (badge_size, badge_size), (0,0,0,0))
            b_draw = ImageDraw.Draw(badge_canvas)
            
            # Draw white filled circle badge
            b_draw.ellipse([0, 0, badge_size, badge_size], fill=(255, 255, 255, 255))
            
            # Center logo inside the badge
            offset_x = (badge_size - logo.width) // 2
            offset_y = (badge_size - logo.height) // 2
            badge_canvas.paste(logo, (offset_x, offset_y), logo)
            
            # Draw white outline border
            b_draw.ellipse([0, 0, badge_size, badge_size], outline=(255, 255, 255, 255), width=4)
            
            # Paste badge in bottom-right corner of image container (like OpenAI GPT-5.6 reference post!)
            image.paste(badge_canvas, (width - badge_size - 30, 780 - badge_size - 30), badge_canvas)
            logo_loaded = True
        except Exception as e:
            log(f"Error drawing logo: {e}")
            
    if not logo_loaded:
        # Fallback premium tech AI symbol badge
        badge_size = 110
        badge_canvas = Image.new("RGBA", (badge_size, badge_size), (0,0,0,0))
        b_draw = ImageDraw.Draw(badge_canvas)
        b_draw.ellipse([0, 0, badge_size, badge_size], fill=(10, 10, 15, 255), outline=(0, 224, 176, 255), width=4)
        try:
            font_badge = ImageFont.truetype("arialbd.ttf", 36)
        except:
            font_badge = ImageFont.load_default()
        b_draw.text((badge_size//2, badge_size//2), "AI", font=font_badge, fill=(0, 224, 176, 255), anchor="mm")
        image.paste(badge_canvas, (width - badge_size - 30, 780 - badge_size - 30), badge_canvas)

    # 3. Draw bottom black container
    draw.rectangle([0, 784, 1080, 1080], fill=(0, 0, 0, 255))

    # 4. Draw white divider line at y=780
    draw.rectangle([0, 780, 1080, 784], fill=(255, 255, 255, 255))

    # 5. Draw Brand Badge
    try:
        font_brand = ImageFont.truetype("arialbd.ttf", 14)
    except:
        font_brand = ImageFont.load_default()
        
    brand_text = "AI PRABODHA"
    bbox_brand = draw.textbbox((0, 0), brand_text, font=font_brand)
    brand_w = bbox_brand[2] - bbox_brand[0]
    brand_h = bbox_brand[3] - bbox_brand[1]
    
    rect_padding_x = 18
    rect_padding_y = 6
    rect_x0 = (width - brand_w) // 2 - rect_padding_x
    rect_y0 = 782 - (brand_h // 2) - rect_padding_y
    rect_x1 = (width + brand_w) // 2 + rect_padding_x
    rect_y1 = 782 + (brand_h // 2) + rect_padding_y
    
    draw.rounded_rectangle([rect_x0, rect_y0, rect_x1, rect_y1], radius=4, fill=(0,0,0,255), outline=(255,255,255,100), width=1)
    draw.text(((width - brand_w)//2, rect_y0 + rect_padding_y - 2), brand_text, font=font_brand, fill=(255,255,255,255))

    # 6. Draw Headline
    headline = "OPENAI IN TALKS TO GIVE U.S. GOVERNMENT A 5% STAKE"
    
    font_size = 52
    font_headline = None
    lines = []
    
    while font_size > 22:
        try:
            font_headline = ImageFont.truetype("arialbd.ttf", font_size)
        except:
            font_headline = ImageFont.load_default()
            break
            
        words = headline.split(' ')
        lines = []
        curr_line = []
        for w in words:
            curr_line.append(w)
            test_line = " ".join(curr_line)
            bbox = draw.textbbox((0, 0), test_line, font=font_headline)
            if bbox[2] - bbox[0] > (1080 - 96): # 48px padding on each side
                curr_line.pop()
                lines.append(" ".join(curr_line))
                curr_line = [w]
        if curr_line:
            lines.append(" ".join(curr_line))
            
        if len(lines) <= 3:
            break
        font_size -= 2

    # Calculate total text height and center vertically in bottom 296px box (y=784 to 1080)
    line_h = font_size * 1.22
    total_text_h = len(lines) * line_h
    curr_y = 784 + (296 - total_text_h) // 2
    
    for line in lines:
        bbox_l = draw.textbbox((0, 0), line, font=font_headline)
        line_w = bbox_l[2] - bbox_l[0]
        draw.text(((width - line_w) // 2, curr_y), line, font=font_headline, fill=(255, 255, 255, 255))
        curr_y += line_h

    final_image = image.convert("RGB")
    final_image.save(IMAGE_PATH, "JPEG", quality=95)
    log(f"Successfully rendered post image to {IMAGE_PATH}")

    # (File preservation: local assets are not deleted)
    pass

def post_to_instagram():
    caption = """🚨 GOVT STAKE IN OPENAI? OpenAI is reportedly in early discussions to grant the U.S. government a 5% stake in the company.

CEO Sam Altman reportedly argued this move could help distribute the benefits of AI to the public and align national security interests. This comes amidst intense scrutiny over AI regulation.

Should governments own stakes in leading AI laboratories? Let us know your thoughts below! 👇

#OpenAI #SamAltman #ArtificialIntelligence #TechNews #Innovation #SVPCET"""

    log("Initializing instagrapi client...")
    from instagrapi import Client as InstaClient
    cl = InstaClient()
    cl.delay_range = [3, 8]

    # Set Android device details to bypass robot/server block
    cl.set_user_agent("Instagram 219.0.0.12.117 Android (29/10; 480dpi; 1080x2170; OnePlus; HD1903; hotdogb; qcom; en_US; 340919424)")

    session_loaded = False
    if os.path.exists(SESSION_FILE):
        try:
            log("Loading cached session settings...")
            cl.load_settings(SESSION_FILE)
            session_loaded = True
        except Exception as e:
            log(f"Session load failed: {e}")

    try:
        if session_loaded:
            log("Logging in via cached session...")
            cl.login(USERNAME, PASSWORD)
        else:
            log("Performing fresh login...")
            cl.login(USERNAME, PASSWORD)
            cl.dump_settings(SESSION_FILE)
            log("Fresh login success. Session saved.")
    except Exception as e:
        log(f"First login attempt failed: {e}. Retrying fresh login...")
        try:
            cl.login(USERNAME, PASSWORD)
            cl.dump_settings(SESSION_FILE)
            log("Login retry success. Session saved.")
        except Exception as ex:
            log(f"Login failed: {ex}")
            
            # Check if user has sessionid cookie to bypass
            session_id = os.getenv("INSTAGRAM_SESSION_ID", "")
            if session_id:
                log("Attempting login via INSTAGRAM_SESSION_ID...")
                cl.login_by_sessionid(session_id)
                cl.dump_settings(SESSION_FILE)
                log("SessionID login success!")
            else:
                log("ERROR: Could not log in. If you get blocked by Instagram, log in on your browser, copy the 'sessionid' cookie, and add it to your environment variables to bypass.")
                sys.exit(1)

    log("Uploading post...")
    media = cl.photo_upload(IMAGE_PATH, caption)
    log(f"SUCCESS! Posted to Instagram! Media ID: {media.id}, Code: {media.code}")

if __name__ == "__main__":
    render_image()
    # Check if we should post
    if "--render-only" in sys.argv:
        log("Render only. Skipping post.")
    else:
        post_to_instagram()
