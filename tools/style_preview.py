#!/usr/bin/env python3
"""Style Preview Generator: creates Telegram-ready style cards with preview images.
Usage: python tools/style_preview.py [--all|--style <id>] [--telegram]
Generates markdown/HTML for Telegram bot /styles command.
"""
import json, os, sys, subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent
MEDIA = ROOT / "media"
STYLES_DIR = ROOT / "styles"

def load_all_styles():
    """Load all style cards from styles/lemo-*.json and index.json"""
    styles = {}
    
    # Load from index.json first
    idx_file = STYLES_DIR / "index.json"
    if idx_file.exists():
        idx = json.load(open(idx_file))
        for sid, data in idx.get("styles", {}).items():
            styles[sid] = data
    
    # Override/enhance with individual card files
    for card_file in STYLES_DIR.glob("lemo-*.json"):
        try:
            card = json.load(open(card_file))
            sid = card.get("id")
            if sid:
                styles[sid] = card
        except Exception as e:
            print(f"Warning: failed to load {card_file}: {e}")
    
    return styles

def format_style_card(style):
    """Format a style for Telegram markdown."""
    name = style.get("name", style.get("id", "Unknown"))
    summary = style.get("summary", "No description")
    triggers = style.get("triggers", [])
    
    tokens = style.get("style_tokens", {})
    caption = tokens.get("caption", {})
    preset = caption.get("preset", "bold-pop")
    font = tokens.get("font", "Montserrat")
    accent = tokens.get("accent", "#FFD43B")
    motion = tokens.get("motion", "kenburns")
    transition = tokens.get("transition", {})
    trans_type = transition.get("type", "fade")
    recipe = style.get("recipe", "")
    music = style.get("music", "docu-pluck")
    
    # Director style
    director_style = style.get("director_style", "classic")
    
    # Camera style
    cam = style.get("camera_style", {})
    cam_base = cam.get("base", ["drift"])
    amp_mul = cam.get("amp_mul", 1.0)
    
    # Palette
    palette = tokens.get("palette", [])
    palette_str = " ".join(f"`{c}`" for c in palette[:4])
    
    lines = [
        f"🎨 **{name}**",
        f"_{summary}_",
        "",
        f"**Look:** `{preset}` captions, `{font}`, `{motion}` motion, `{trans_type}` transitions",
        f"**Palette:** {palette_str}",
        f"**Accent:** `{accent}`",
        f"**Music:** `{music}` ({style.get('music_volume', 0.2)*100:.0f}%)",
    ]
    
    if recipe:
        lines.append(f"**Recipe:** `{recipe}`")
    
    lines.extend([
        f"**Director:** `{director_style}`",
        f"**Camera:** {', '.join(cam_base)} (amp ×{amp_mul})",
        "",
        f"**Triggers:** {', '.join(f'`{t}`' for t in triggers[:6])}",
    ])
    
    # Director essence
    director = style.get("director", {})
    if director.get("essence"):
        lines.extend(["", f"*\"{director['essence']}\"*"])
    
    return "\n".join(lines)

def generate_preview_image(style_id, out_path):
    """Generate a preview image for a style using Remotion (optional, heavy)."""
    # This would require a full Remotion render - skipping for now
    # Could create a simple canvas with style tokens instead
    pass

def create_simple_preview(style, out_path):
    """Create a simple visual preview using PIL."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    
    tokens = style.get("style_tokens", {})
    palette = tokens.get("palette", ["#0d1117", "#161b22", "#58a6ff"])
    accent = tokens.get("accent", "#58a6ff")
    font_name = tokens.get("font", "JetBrains Mono")
    
    # Create 1080x1920 preview
    w, h = 540, 960  # half size for speed
    bg = palette[0] if palette else "#0d1117"
    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)
    
    # Title area
    title_h = int(h * 0.15)
    draw.rectangle([0, 0, w, title_h], fill=palette[1] if len(palette) > 1 else "#161b22")
    
    # Accent line
    draw.line([(20, title_h), (w-20, title_h)], fill=accent, width=4)
    
    # Content area - simulate code editor
    content_y = title_h + 40
    line_h = 36
    code_lines = [
        "fn handle_request(req) -> Response {",
        "    let trace = Trace::new(\"payment\");",
        "    let result = trace.span(\"db_query\")",
        "        .run(|| db.query(sql))?;",
        "    Ok(Response::json(result))",
        "}",
    ]
    
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 20)
    except:
        font = ImageFont.load_default()
    
    for i, line in enumerate(code_lines):
        y = content_y + i * line_h
        color = accent if "trace" in line or "span" in line else "#e5e7eb"
        draw.text((40, y), line, font=font, fill=color)
    
    # Caption preview at bottom
    cap_y = h - 120
    draw.rectangle([20, cap_y, w-20, cap_y+80], fill="#0d1117CC", outline=accent, width=2)
    caption_text = "This is how captions look in this style"
    draw.text((40, cap_y + 20), caption_text, font=font, fill="#e5e7eb")
    
    # Style name
    draw.text((40, 30), style.get("name", style.get("id", "Style")), font=font, fill=accent)
    
    img.save(out_path, quality=90)
    return True

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="List all styles")
    parser.add_argument("--style", help="Show specific style")
    parser.add_argument("--telegram", action="store_true", help="Output Telegram markdown")
    parser.add_argument("--previews", action="store_true", help="Generate preview images")
    args = parser.parse_args()
    
    styles = load_all_styles()
    
    # Filter to Lemo styles only
    lemo_styles = {k: v for k, v in styles.items() if k.startswith("lemo-") or k in ("fastedit", "upload-3", "upload-6", "upload-7")}
    
    if args.style:
        style = lemo_styles.get(args.style) or styles.get(args.style)
        if not style:
            print(f"Style '{args.style}' not found")
            sys.exit(1)
        
        if args.telegram:
            print(format_style_card(style))
        else:
            print(json.dumps(style, indent=2))
        
        if args.previews:
            out = MEDIA / "previews" / f"{args.style}.jpg"
            out.parent.mkdir(parents=True, exist_ok=True)
            if create_simple_preview(style, out):
                print(f"Preview saved to {out}")
        return
    
    if args.all or not args.style:
        if args.telegram:
            # Telegram /styles command output
            print("🎨 **Available Styles**\n")
            for sid, style in sorted(lemo_styles.items()):
                name = style.get("name", sid)
                summary = style.get("summary", "")[:80]
                print(f"• **{name}** (`{sid}`) — {summary}...")
            print("\nUse `/style <id>` to apply, `/preview <id>` for visual preview")
        else:
            for sid, style in sorted(lemo_styles.items()):
                print(f"\n{'='*60}")
                print(f"{style.get('name', sid)} ({sid})")
                print(f"{style.get('summary', 'No description')}")
                tokens = style.get("style_tokens", {})
                print(f"  Caption: {tokens.get('caption',{}).get('preset','?')} | Font: {tokens.get('font','?')} | Motion: {tokens.get('motion','?')}")
                print(f"  Accent: {tokens.get('accent','?')} | Music: {style.get('music','?')}")
                print(f"  Director: {style.get('director_style','?')}")

if __name__ == "__main__":
    main()