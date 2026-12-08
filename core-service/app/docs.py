"""Halaman /api/docs bergaya aplikasi Healthify (hijau, Nunito, maskot Kapsi).

Isi dokumentasinya tetap dibuat otomatis oleh FastAPI dari kode (openapi.json);
file ini hanya mengatur tampilannya.
"""
from fastapi.responses import HTMLResponse

SWAGGER_VERSION = "5.17.14"
KAPSI_SVG = '<svg width="96" height="96" viewBox="0 0 140 140" role="img" aria-label="Kapsi" style="flex-shrink:0;overflow:visible"><path d="M58 118v12h-5M82 118v12h5" stroke="#1F4D36" stroke-width="3.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M40 90q-9 6-11 15" stroke="#1F4D36" stroke-width="3.4" fill="none" stroke-linecap="round"/><path d="M100 86q12-8 13-24" stroke="#1F4D36" stroke-width="3.4" fill="none" stroke-linecap="round"/><path d="M40 78V88a30 30 0 0 0 60 0V78z" fill="#58B368"/><path d="M40 78V52a30 30 0 0 1 60 0V78z" fill="#C9EDB6"/><rect x="40" y="22" width="60" height="96" rx="30" fill="none" stroke="#1F4D36" stroke-width="3"/><path d="M40 78h60" stroke="#1F4D36" stroke-width="3"/><rect x="48" y="32" width="7" height="16" rx="3.5" fill="#fff" opacity="0.8"/><path d="M70 22v-9" stroke="#1F4D36" stroke-width="3" stroke-linecap="round"/><path d="M70 15c-8-10-18-6-16 0 4 4 11 3 16 0z" fill="#58B368" stroke="#1F4D36" stroke-width="2.4" stroke-linejoin="round"/><path d="M70 13c6-10 18-8 16-2-4 5-11 5-16 2z" fill="#58B368" stroke="#1F4D36" stroke-width="2.4" stroke-linejoin="round"/><ellipse cx="60" cy="58" rx="4.5" ry="5.5" fill="#1F4D36"/><ellipse cx="80" cy="58" rx="4.5" ry="5.5" fill="#1F4D36"/><circle cx="61.6" cy="55.8" r="1.7" fill="#fff"/><circle cx="81.6" cy="55.8" r="1.7" fill="#fff"/><ellipse cx="52" cy="67" rx="4.5" ry="2.8" fill="#F4A3A0"/><ellipse cx="88" cy="67" rx="4.5" ry="2.8" fill="#F4A3A0"/><path d="M63 66q7 7 14 0" stroke="#1F4D36" stroke-width="2.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>'

THEME_CSS = """
body{margin:0;background:#EEF7E8;font-family:Nunito,system-ui,sans-serif;color:#1D2B22}
.hf-hero{max-width:1100px;margin:0 auto;padding:28px 20px 8px;display:flex;align-items:center;gap:18px}
.hf-hero h1{margin:0;font-size:32px;font-weight:900;color:#1F5C42}
.hf-hero p{margin:4px 0 0;font-size:16px;font-weight:600;color:#55675C;max-width:720px}
.hf-pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.hf-pills span{background:#fff;border:1.5px solid #DCEBD3;border-radius:999px;padding:4px 12px;font-size:13px;font-weight:800;color:#2E7D5B}
.swagger-ui{font-family:Nunito,system-ui,sans-serif}
.swagger-ui .wrapper{max-width:1100px}
.swagger-ui .info{margin:8px 0 16px}
.swagger-ui .info .title{display:none}
.swagger-ui .info .description p,.swagger-ui .info .description li{font-size:15px;font-family:Nunito,sans-serif;color:#1D2B22}
.swagger-ui .info a{color:#2E7D5B}
.swagger-ui .scheme-container{background:#fff;border:1.5px solid #DCEBD3;border-radius:22px;box-shadow:0 3px 0 #DCEBD3;margin:0 auto 16px;max-width:1060px;padding:16px 20px}
.swagger-ui .btn{border-radius:14px;font-family:Nunito,sans-serif;font-weight:800}
.swagger-ui .btn.authorize{color:#2E7D5B;border:2px solid #2E7D5B;background:#fff;box-shadow:0 3px 0 #2E7D5B}
.swagger-ui .btn.authorize svg{fill:#2E7D5B}
.swagger-ui .btn.execute{background:#2E7D5B;border-color:#2E7D5B;box-shadow:0 3px 0 #1F5C42}
.swagger-ui .opblock-tag{font-family:Nunito,sans-serif;font-size:22px;font-weight:900;color:#1D2B22;border-bottom:2px solid #DCEBD3}
.swagger-ui .opblock-tag small{font-size:14px;font-weight:600;color:#55675C}
.swagger-ui .opblock{border-radius:18px;border-width:1.5px;box-shadow:0 3px 0 rgba(0,0,0,.06);margin:0 0 10px}
.swagger-ui .opblock .opblock-summary{padding:8px 12px}
.swagger-ui .opblock .opblock-summary-method{border-radius:10px;font-family:Nunito,sans-serif;font-weight:900;min-width:74px}
.swagger-ui .opblock .opblock-summary-description{font-family:Nunito,sans-serif;font-weight:700;color:#1D2B22}
.swagger-ui .opblock.opblock-get{background:#F1F7FD;border-color:#BCD5EE}
.swagger-ui .opblock.opblock-get .opblock-summary-method{background:#2F6FB0}
.swagger-ui .opblock.opblock-post{background:#EFF8EA;border-color:#BFE0B0}
.swagger-ui .opblock.opblock-post .opblock-summary-method{background:#2E7D5B}
.swagger-ui .opblock.opblock-put{background:#FFF8E6;border-color:#F1D88E}
.swagger-ui .opblock.opblock-put .opblock-summary-method{background:#B07B00}
.swagger-ui .opblock.opblock-delete{background:#FDF0EE;border-color:#F1C2BA}
.swagger-ui .opblock.opblock-delete .opblock-summary-method{background:#C0392B}
.swagger-ui .opblock-body pre.microlight{border-radius:12px}
.swagger-ui .model-box,.swagger-ui section.models{border-radius:18px}
.swagger-ui section.models{border:1.5px solid #DCEBD3;background:#fff}
.swagger-ui .response-col_status{font-weight:900}
.swagger-ui table thead tr td,.swagger-ui table thead tr th{font-family:Nunito,sans-serif}
"""


def docs_page(openapi_url: str, title: str) -> HTMLResponse:
    html = f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@{SWAGGER_VERSION}/swagger-ui.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800;900&display=swap" rel="stylesheet">
<style>{THEME_CSS}</style></head>
<body>
<header class="hf-hero">{KAPSI_SVG}
<div><h1>Healthify API</h1>
<p>Skor risiko musiman, kesiapan stok obat, apotek terdekat, dan kondisi pengguna. Data uji saja, bukan diagnosis.</p>
<div class="hf-pills"><span>Base URL: https://healthify.stei.site/api</span><span>Pengguna: Bearer JWT</span><span>Kelompok lain: X-API-Key</span></div></div>
</header>
<div id="swagger-ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@{SWAGGER_VERSION}/swagger-ui-bundle.js"></script>
<script>
SwaggerUIBundle({{
  url: "{openapi_url}",
  dom_id: "#swagger-ui",
  docExpansion: "list",
  defaultModelsExpandDepth: 0,
  persistAuthorization: true,
  displayRequestDuration: true,
  tryItOutEnabled: false,
}});
</script>
</body></html>"""
    return HTMLResponse(html)
