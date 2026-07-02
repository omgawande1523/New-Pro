import os
import sys
import json
import time
import re
import datetime
import urllib.request
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import requests
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageColor
from instagrapi import Client as InstaClient

# Load environment variables
load_dotenv()

# Configuration
USERNAME = os.getenv("INSTAGRAM_USERNAME", "ai_prabodha")
PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "AIprabodha@1234")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Directory configurations
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SESSION_FILE = os.path.join(BASE_DIR, "session.json")
LOG_FILE = os.path.join(BASE_DIR, "automation_log.txt")

os.makedirs(ASSETS_DIR, exist_ok=True)

# URL for fonts
FONT_BOLD_URL = "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat-Bold.ttf"
FONT_REGULAR_URL = "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat-Regular.ttf"

FONT_BOLD_PATH = os.path.join(ASSETS_DIR, "Montserrat-Bold.ttf")
FONT_REGULAR_PATH = os.path.join(ASSETS_DIR, "Montserrat-Regular.ttf")

def log_message(message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_msg = f"[{timestamp}] {message}"
    print(formatted_msg)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(formatted_msg + "\n")

def download_fonts():
    """Downloads premium Montserrat fonts if they do not exist."""
    for url, path, name in [
        (FONT_BOLD_URL, FONT_BOLD_PATH, "Montserrat Bold"),
        (FONT_REGULAR_URL, FONT_REGULAR_PATH, "Montserrat Regular")
    ]:
        if not os.path.exists(path):
            log_message(f"Downloading {name} font...")
            try:
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                with open(path, "wb") as f:
                    f.write(response.content)
                log_message(f"Successfully downloaded {name} font.")
            except Exception as e:
                log_message(f"Error downloading font: {e}")
                # Create standard system font fallback if download fails

def fetch_rss_feeds():
    """Fetches AI news from Google News and TechCrunch RSS feeds."""
    feeds = [
        ("Google News AI", "https://news.google.com/rss/search?q=artificial+intelligence&hl=en-US&gl=US&ceid=US:en"),
        ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
        ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/")
    ]
    
    articles = []
    
    for feed_name, url in feeds:
        log_message(f"Fetching news from {feed_name}...")
        try:
            # We use simple urllib or requests to fetch xml and parse it manually or via feedparser if available
            response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            response.raise_for_status()
            
            root = ET.fromstring(response.content)
            channel = root.find("channel")
            if channel is None:
                continue
                
            items = channel.findall("item")
            log_message(f"Found {len(items)} items in {feed_name}")
            
            for item in items[:15]:  # Limit to top 15 items per feed
                title_elem = item.find("title")
                desc_elem = item.find("description")
                link_elem = item.find("link")
                pub_elem = item.find("pubDate")
                
                title = title_elem.text if title_elem is not None else ""
                desc_html = desc_elem.text if desc_elem is not None else ""
                link = link_elem.text if link_elem is not None else ""
                pub_date = pub_elem.text if pub_elem is not None else ""
                
                # Clean description of HTML tags
                soup = BeautifulSoup(desc_html, "html.parser")
                description = soup.get_text()
                
                articles.append({
                    "title": title.strip(),
                    "description": description.strip(),
                    "link": link.strip(),
                    "pub_date": pub_date.strip(),
                    "source": feed_name
                })
        except Exception as e:
            log_message(f"Error parsing feed {feed_name}: {e}")
            
    log_message(f"Total compiled articles: {len(articles)}")
    return articles

def select_and_summarize_news(articles):
    """Uses Gemini API to select the single most important news and format it."""
    if not articles:
        log_message("No articles available to process.")
        return None
        
    # Check if Gemini API key exists
    if not GEMINI_API_KEY:
        log_message("GEMINI_API_KEY is not defined. Using local fallback heuristic...")
        return get_fallback_summary(articles)
        
    # Format articles for prompt
    articles_text = ""
    for i, art in enumerate(articles[:30]):  # Provide top 30 articles
        articles_text += f"[{i}] SOURCE: {art['source']}\nTITLE: {art['title']}\nSUMMARY: {art['description']}\n\n"
        
    prompt = f"""
You are an expert AI journalist and editor for the Instagram channel "@ai_prabodha_svpcet".
Your audience expects high-value, genuine, and worthful artificial intelligence news.
Review the following list of today's AI news articles:

{articles_text}

Analyze the articles and select the SINGLE most important, impactful, and exciting news of the day.
Format your selection as a JSON object with the following fields:
1. "headline": A very short, punchy title for the Instagram infographic. MAX 35 characters. Uppercase. E.g. "OPENAI RELEASES SORA" or "GOOGLE UNVEILS GEMINI 2.0".
2. "bullet_points": An array of exactly 3 bullet points summarizing the news for the post card.
   - Point 1: What is the news? (Max 80 characters)
   - Point 2: Key capability or detail of the announcement. (Max 80 characters)
   - Point 3: Impact or why it matters. (Max 80 characters)
3. "caption": A compelling Instagram caption. Start with a hook, include a structured summary of the news, credit the source, and add relevant, high-traffic hashtags (e.g. #ai #artificialintelligence #tech #innovation #aiprabodha). Do not include any HTML tags or markdown bold (**).

Ensure the JSON output is strictly valid JSON without any markdown code block wraps (like ```json ... ```). Output ONLY raw JSON.
"""
    
    try:
        from google import genai
        from google.genai import types
        
        log_message("Sending articles to Gemini for selection and summarization...")
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        
        result_text = response.text.strip()
        data = json.loads(result_text)
        log_message(f"Selected headline: {data.get('headline')}")
        return data
    except Exception as e:
        log_message(f"Gemini API execution failed: {e}. Falling back to heuristic summarizer.")
        return get_fallback_summary(articles)

def get_fallback_summary(articles):
    """Heuristic fallback to pick the first relevant article if Gemini is unavailable."""
    # Try to find a news item with longer titles indicating good content, or just pick the first
    selected = articles[0]
    for art in articles:
        # Avoid simple indexing articles, search for keywords
        if any(kw in art['title'].lower() for kw in ["openai", "google", "meta", "nvidia", "claude", "microsoft", "llm", "ai"]):
            selected = art
            break
            
    headline = selected['title']
    # Clean headline: remove source suffix e.g. " - TechCrunch"
    headline = re.sub(r'\s+-\s+.*$', '', headline)
    headline = re.sub(r'\s*\|\s*.*$', '', headline)
    if len(headline) > 35:
        headline = headline[:32] + "..."
    headline = headline.upper()
    
    # Bullet points from description
    desc = selected['description']
    sentences = re.split(r'(?<=[.!?])\s+', desc)
    bullets = []
    for s in sentences:
        s_clean = s.strip()
        if len(s_clean) > 15 and len(bullets) < 3:
            bullets.append(s_clean[:77] + "..." if len(s_clean) > 80 else s_clean)
            
    # Add dummy bullets if not enough sentences
    while len(bullets) < 3:
        bullets.append("Latest updates on artificial intelligence breakthroughs.")
        
    caption = f"🚀 AI NEWS UPDATE: {selected['title']}\n\n{selected['description']}\n\nSource: {selected['source']}\n\n#ai #artificialintelligence #tech #innovation #news #aiprabodha"
    
    return {
        "headline": headline,
        "bullet_points": bullets,
        "caption": caption
    }

def draw_text_wrapped(draw, text, position, font, max_width, fill):
    """Draws text while wrapping it to fit the maximum width."""
    x, y = position
    words = text.split(' ')
    lines = []
    current_line = []
    
    for word in words:
        current_line.append(word)
        # Check width of current line
        line_str = ' '.join(current_line)
        bbox = draw.textbbox((0, 0), line_str, font=font)
        w = bbox[2] - bbox[0]
        if w > max_width:
            current_line.pop()
            lines.append(' '.join(current_line))
            current_line = [word]
            
    if current_line:
        lines.append(' '.join(current_line))
        
    line_height = draw.textbbox((0, 0), "Test", font=font)[3] - draw.textbbox((0, 0), "Test", font=font)[1] + 8
    
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
        
    return y  # Return new y position after drawing the text block

def generate_infographic(news_data):
    """Generates a premium cyber-tech infographic card (1080x1080px)."""
    log_message("Generating infographic image...")
    download_fonts()
    
    headline = news_data.get("headline", "AI BREAKTHROUGH")
    bullets = news_data.get("bullet_points", ["Detail 1", "Detail 2", "Detail 3"])
    
    # 1. Base Image - Dark Slate gradient background
    width, height = 1080, 1080
    image = Image.new("RGBA", (width, height), (13, 17, 23, 255)) # Base color #0D1117
    draw = ImageDraw.Draw(image)
    
    # Draw simple gradient
    for y in range(height):
        # Blend from #0F141C (15, 20, 28) to #07090D (7, 9, 13)
        r = int(15 - (8 * (y / height)))
        g = int(20 - (11 * (y / height)))
        b = int(28 - (15 * (y / height)))
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
        
    # 2. Draw futuristic grid lines
    grid_color = (22, 34, 53, 120)  # Hex #162235 with transparency
    grid_spacing = 80
    for x in range(0, width, grid_spacing):
        draw.line([(x, 0), (x, height)], fill=grid_color, width=1)
    for y in range(0, height, grid_spacing):
        draw.line([(0, y), (width, y)], fill=grid_color, width=1)
        
    # 3. Create glassmorphism overlay card (Semi-transparent overlay)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    
    # Card coordinates (center of the image)
    card_x1, card_y1 = 80, 180
    card_x2, card_y2 = 1000, 920
    
    # Draw glassmorphism card background - dark, translucent navy
    overlay_draw.rounded_rectangle(
        [card_x1, card_y1, card_x2, card_y2],
        radius=25,
        fill=(16, 22, 34, 210),  # #101622 with ~82% opacity
        outline=(31, 46, 69, 255),  # #1F2E45 border
        width=2
    )
    
    # Draw neon cyan border accent on the card (top-left and bottom-right brackets)
    cyan_accent = (0, 240, 255, 255)  # Neon Cyan #00F0FF
    bracket_len = 50
    # Top-Left corner
    overlay_draw.line([(card_x1, card_y1 + bracket_len), (card_x1, card_y1), (card_x1 + bracket_len, card_y1)], fill=cyan_accent, width=4)
    # Bottom-Right corner
    overlay_draw.line([(card_x2 - bracket_len, card_y2), (card_x2, card_y2), (card_x2, card_y2 - bracket_len)], fill=cyan_accent, width=4)
    
    # Composite the overlay onto the main image
    image = Image.alpha_composite(image, overlay)
    draw = ImageDraw.Draw(image)
    
    # 4. Load Fonts
    try:
        font_headline = ImageFont.truetype(FONT_BOLD_PATH, 42)
        font_sub = ImageFont.truetype(FONT_BOLD_PATH, 24)
        font_body = ImageFont.truetype(FONT_REGULAR_PATH, 28)
        font_footer = ImageFont.truetype(FONT_REGULAR_PATH, 22)
    except Exception as e:
        log_message(f"Failed to load Montserrat font. Error: {e}. Using default.")
        font_headline = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_body = ImageFont.load_default()
        font_footer = ImageFont.load_default()
        
    # 5. Draw Header Branding (outside the card, or at the top)
    draw.text((width // 2, 80), "DAILY AI BREAKTHROUGH", font=font_sub, fill=(0, 240, 255, 255), anchor="mm")
    # Draw glowing dots near header
    draw.ellipse([width // 2 - 190, 77, width // 2 - 184, 83], fill=(0, 240, 255, 255))
    draw.ellipse([width // 2 + 184, 77, width // 2 + 190, 83], fill=(0, 240, 255, 255))
    
    # 6. Draw Headline inside the card
    headline_y = card_y1 + 60
    # We draw headline center-aligned
    # Split headline into two lines if it's too long
    words = headline.split(' ')
    lines = []
    current = []
    for w in words:
        current.append(w)
        test_line = ' '.join(current)
        bbox = draw.textbbox((0, 0), test_line, font=font_headline)
        if bbox[2] - bbox[0] > (card_x2 - card_x1 - 100):
            current.pop()
            lines.append(' '.join(current))
            current = [w]
    if current:
        lines.append(' '.join(current))
        
    curr_y = headline_y
    for line in lines[:2]:  # Keep max 2 lines
        draw.text((width // 2, curr_y), line, font=font_headline, fill=(255, 255, 255, 255), anchor="mm")
        curr_y += 55
        
    # Draw divider line below headline
    divider_y = curr_y + 20
    draw.line([(card_x1 + 80, divider_y), (card_x2 - 80, divider_y)], fill=(31, 46, 69, 255), width=2)
    # Add a glowing accent in the center of the divider
    draw.line([(width // 2 - 60, divider_y), (width // 2 + 60, divider_y)], fill=(0, 240, 255, 255), width=3)
    
    # 7. Draw Bullet Points
    bullet_y_start = divider_y + 50
    item_gap = 100
    
    for i, bullet in enumerate(bullets[:3]):
        y_pos = bullet_y_start + (i * item_gap)
        # Bullet indicator (Cyan Square)
        bullet_size = 14
        bx = card_x1 + 60
        by = y_pos + 8
        draw.rectangle([bx, by, bx + bullet_size, by + bullet_size], fill=(0, 240, 255, 255))
        
        # Text block
        text_x = bx + 40
        draw_text_wrapped(draw, bullet, (text_x, y_pos), font_body, card_x2 - text_x - 60, (226, 232, 240, 255))
        
    # 8. Draw Footer Branding
    footer_y = card_y2 - 60
    # Custom Instagram logo representation: a simple box with circle
    logo_size = 20
    lx = card_x1 + 60
    ly = footer_y + 2
    # Draw outer box
    draw.rectangle([lx, ly, lx + logo_size, ly + logo_size], outline=(142, 156, 174, 255), width=2)
    # Draw inner circle
    draw.ellipse([lx + 5, ly + 5, lx + logo_size - 5, ly + logo_size - 5], outline=(142, 156, 174, 255), width=2)
    # Draw dot
    draw.ellipse([lx + logo_size - 5, ly + 3, lx + logo_size - 3, ly + 5], fill=(142, 156, 174, 255))
    
    # Draw text label next to logo
    draw.text((lx + 32, footer_y), "@ai_prabodha_svpcet", font=font_footer, fill=(142, 156, 174, 255))
    
    # Draw page indicator "01/01" or prompt "Swipe for more" or "Save for later" on the right side
    draw.text((card_x2 - 60, footer_y), "SAVE FOR LATER", font=font_footer, fill=(0, 240, 255, 255), anchor="ra")
    
    # 9. Draw outer tech details (corner crosshairs on the whole image)
    margin = 30
    ch_len = 30
    # Top-Left crosshair
    draw.line([(margin, margin), (margin + ch_len, margin)], fill=(40, 56, 80, 255), width=1)
    draw.line([(margin, margin), (margin, margin + ch_len)], fill=(40, 56, 80, 255), width=1)
    # Top-Right crosshair
    draw.line([(width - margin, margin), (width - margin - ch_len, margin)], fill=(40, 56, 80, 255), width=1)
    draw.line([(width - margin, margin), (width - margin, margin + ch_len)], fill=(40, 56, 80, 255), width=1)
    # Bottom-Left crosshair
    draw.line([(margin, height - margin), (margin + ch_len, height - margin)], fill=(40, 56, 80, 255), width=1)
    draw.line([(margin, height - margin), (margin, height - margin - ch_len)], fill=(40, 56, 80, 255), width=1)
    # Bottom-Right crosshair
    draw.line([(width - margin, height - margin), (width - margin - ch_len, height - margin)], fill=(40, 56, 80, 255), width=1)
    draw.line([(width - margin, height - margin), (width - margin, height - margin - ch_len)], fill=(40, 56, 80, 255), width=1)
    
    # Convert RGBA to RGB before saving as JPEG/PNG
    final_image = image.convert("RGB")
    out_path = os.path.join(BASE_DIR, "post.jpg")
    final_image.save(out_path, "JPEG", quality=95)
    log_message(f"Infographic successfully saved to {out_path}")
    return out_path

def post_to_instagram(image_path, caption):
    """Handles logging in to Instagram and uploading the image."""
    log_message("Initializing instagrapi client...")
    cl = InstaClient()
    cl.delay_range = [2, 5]  # Introduce slight delays between requests to mimic human behavior
    
    # Try to load existing session
    session_loaded = False
    if os.path.exists(SESSION_FILE):
        try:
            log_message("Found existing session. Attempting to load...")
            cl.load_settings(SESSION_FILE)
            session_loaded = True
            log_message("Session settings loaded.")
        except Exception as e:
            log_message(f"Failed to load session settings: {e}")
            
    # Try login
    try:
        if session_loaded:
            # Re-verify and login with settings
            try:
                cl.login(USERNAME, PASSWORD)
                log_message("Successfully logged in using cached session!")
            except Exception as login_err:
                log_message(f"Cached session login failed: {login_err}. Performing fresh login...")
                cl.login(USERNAME, PASSWORD)
                cl.dump_settings(SESSION_FILE)
                log_message("Fresh login successful. Session updated.")
        else:
            log_message("Performing fresh login...")
            cl.login(USERNAME, PASSWORD)
            cl.dump_settings(SESSION_FILE)
            log_message("Fresh login successful. Session saved.")
            
        # Verify account connection by retrieving user info
        user_id = cl.user_id_from_username(USERNAME)
        log_message(f"Verified login for user: {USERNAME} (ID: {user_id})")
        
        # Upload photo
        log_message(f"Uploading post to Instagram. Path: {image_path}")
        # Note: instagrapi automatically crops/resizes if necessary, but ours is exactly 1080x1080.
        media = cl.photo_upload(image_path, caption)
        
        log_message(f"Post uploaded successfully! Media ID: {media.id}")
        return True
    except Exception as e:
        log_message(f"Error during Instagram posting: {e}")
        return False

def main(dry_run=False):
    log_message(f"Starting daily AI News posting automation (Dry Run: {dry_run})")
    
    # 1. Fetch RSS Feeds
    articles = fetch_rss_feeds()
    if not articles:
        log_message("Failed to fetch any articles. Aborting process.")
        return
        
    # 2. Select and Summarize news (Gemini or Fallback)
    news_data = select_and_summarize_news(articles)
    if not news_data:
        log_message("Failed to summarize news. Aborting process.")
        return
        
    # 3. Render Infographic Card
    image_path = generate_infographic(news_data)
    
    # 4. Upload to Instagram (Skip if dry-run)
    if dry_run:
        log_message("Dry run mode enabled. Skipping Instagram upload.")
        log_message(f"Drafted Caption:\n{news_data['caption']}")
        return True
    else:
        success = post_to_instagram(image_path, news_data["caption"])
        if success:
            log_message("Daily automation completed successfully.")
            return True
        else:
            log_message("Daily automation encountered errors during posting.")
            return False

if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    main(dry_run=dry)
