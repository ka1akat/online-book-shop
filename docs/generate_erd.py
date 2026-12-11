"""Builds docs/ERD_v3.4_OnlineBookShop.png straight from backend/shop/models.py,
so the diagram always matches the real database (tables, PK, FK, 1-N links).

Run from backend/ (needs Graphviz: `dot`):
    python manage.py shell < ../docs/generate_erd.py
"""
import html
import subprocess
from pathlib import Path

from django.apps import apps
from django.db import models

OUT = Path("../docs/ERD_v3.4_OnlineBookShop.png").resolve()
NEW_TABLES = {"product_languages"}  # new since v3.3 (T-6)

NAVY, PK_BG, FK_BG, GREEN, RED = "#1F3864", "#E6ECF5", "#FBEFCF", "#1E7B3C", "#B00020"

shop_models = list(apps.get_app_config("shop").get_models(include_auto_created=True))


def column_rows(model):
    rows = []
    for field in model._meta.local_fields:
        name = html.escape(field.column)
        if field.primary_key:
            rows.append(f'<tr><td align="left" bgcolor="{PK_BG}"><b>{name}</b></td>'
                        f'<td align="right" bgcolor="{PK_BG}"><font color="{NAVY}"><b>PK</b></font></td></tr>')
        elif isinstance(field, models.ForeignKey):
            rows.append(f'<tr><td align="left" bgcolor="{FK_BG}"><b>{name}</b></td>'
                        f'<td align="right" bgcolor="{FK_BG}"><font color="{RED}"><b>FK</b></font></td></tr>')
        else:
            extra = " (unique)" if field.unique else ""
            rows.append(f'<tr><td align="left">{name}{extra}</td><td></td></tr>')
    return "".join(rows)


lines = [
    "digraph ERD {",
    'graph [rankdir=TB, splines=ortho, nodesep=0.45, ranksep=0.9, fontname="Helvetica", fontsize=26, labelloc=t, pad=0.4,',
    f' label=<<b>ERD v3.4 - Online Book Shop database ({len(shop_models)} tables), generated from backend/shop/models.py</b>'
    '<br/><font point-size="16">1 - N = one-to-many. Blue = primary key, yellow = foreign key, green = new since v3.3 (product_languages, T-6).'
    '<br/>Removed in T-1: products.genre, stock_log.changed_by, addresses.street/building, employees.login/full_name/password_hash.'
    '<br/>T-2: orders.address_id is NOT NULL.</font>>];',
    'node [shape=plain, fontname="Helvetica", fontsize=14];',
    'edge [arrowhead=none, color="#333333", penwidth=1.4, fontname="Helvetica", fontsize=14, fontcolor="#B00020"];',
]
for model in shop_models:
    table = model._meta.db_table
    head = GREEN if table in NEW_TABLES else NAVY
    lines.append(
        f'"{table}" [label=<<table border="1" cellborder="0" cellspacing="0" cellpadding="6" color="{head}">'
        f'<tr><td colspan="2" bgcolor="{head}"><font color="white"><b>{table.upper()}</b></font></td></tr>'
        f"{column_rows(model)}</table>>];"
    )
for model in shop_models:
    for field in model._meta.local_fields:
        if isinstance(field, models.ForeignKey):
            target = field.related_model._meta.db_table
            if target in {m._meta.db_table for m in shop_models}:
                lines.append(f'"{target}" -> "{model._meta.db_table}" [taillabel="1", headlabel="N"];')
lines.append("}")

subprocess.run(["dot", "-Tpng", "-Gdpi=110", "-o", str(OUT)], input="\n".join(lines), text=True, check=True)
print("saved", OUT)
