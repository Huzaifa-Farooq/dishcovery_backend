import json
from pathlib import Path

from app.main import app

spec = json.dumps(app.openapi()).replace("</", "<\\/")

html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Dishcovery API</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
</head>
<body>
  <div id="swagger"></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({{ spec: {spec}, dom_id: "#swagger", supportedSubmitMethods: [] }});
  </script>
</body>
</html>"""

out = Path("../../site")
out.mkdir(exist_ok=True)
(out / "index.html").write_text(html, encoding="utf-8")
