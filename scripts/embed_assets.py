from pathlib import Path

index_path = Path("static/index.html")
css_path = Path("static/styles.css")
js_path = Path("static/app.js")

html = index_path.read_text(encoding="utf-8")
css = css_path.read_text(encoding="utf-8")
js = js_path.read_text(encoding="utf-8")

# Embed style
if "</head>" in html:
    style_block = f"""  <link rel="stylesheet" href="styles.css">
  <link rel="stylesheet" href="/static/styles.css">
  <style>
{css}
  </style>
</head>"""
    # Remove existing link to styles.css
    import re
    html = re.sub(r'<link\s+rel=["\']stylesheet["\']\s+href=["\'][^"\']*styles\.css["\']\s*>', '', html)
    html = html.replace("</head>", style_block)

# Embed script
if "</body>" in html:
    script_block = f"""  <script src="app.js"></script>
  <script src="/static/app.js"></script>
  <script>
{js}
  </script>
</body>"""
    # Remove existing script to app.js
    import re
    html = re.sub(r'<script\s+src=["\'][^"\']*app\.js["\']\s*></script>', '', html)
    html = html.replace("</body>", script_block)

index_path.write_text(html, encoding="utf-8")
print(f"Updated index.html: length={len(html)} bytes")
