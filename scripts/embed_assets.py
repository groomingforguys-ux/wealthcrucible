from pathlib import Path
import re

index_path = Path("static/index.html")
css_path = Path("static/styles.css")
js_path = Path("static/app.js")

html = index_path.read_text(encoding="utf-8")
css = css_path.read_text(encoding="utf-8")
js = js_path.read_text(encoding="utf-8")

# Clean existing style tags
html = re.sub(r'\s*<style>.*?</style>\s*', '\n', html, flags=re.DOTALL)
html = re.sub(r'\s*<link\s+rel=["\']stylesheet["\']\s+href=["\'][^"\']*styles\.css["\']\s*>\s*', '\n', html)

# Clean existing script tags at bottom
html = re.sub(r'\s*<script\s+src=["\'][^"\']*app\.js["\']\s*></script>\s*', '\n', html)
html = re.sub(r'\s*<script>.*?</script>\s*</body>', '\n</body>', html, flags=re.DOTALL)

# Re-embed style cleanly before </head>
style_block = f"""  <link rel="stylesheet" href="styles.css">
  <link rel="stylesheet" href="/static/styles.css">
  <style>
{css}
  </style>
</head>"""
html = html.replace("</head>", style_block)

# Re-embed script cleanly before </body>
script_block = f"""  <script src="app.js"></script>
  <script src="/static/app.js"></script>
  <script>
{js}
  </script>
</body>"""
html = html.replace("</body>", script_block)

index_path.write_text(html, encoding="utf-8")
print(f"Cleanly embedded assets in index.html: length={len(html)} bytes")
