# Diagram Patterns for Academic Proposals

Matplotlib code templates for creating diagrams embedded in DOCX proposals.

## Setup

```python
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
```

## Use Case Diagram

```python
def draw_stick_man(ax, x, y, label, color='#333333'):
    circle = plt.Circle((x, y+1.5), 0.25, fill=False, edgecolor=color, linewidth=2)
    ax.add_patch(circle)
    ax.plot([x, x], [y+1.25, y+0.5], color=color, linewidth=2)
    ax.plot([x-0.4, x+0.4], [y+1.0, y+1.0], color=color, linewidth=2)
    ax.plot([x-0.3, x], [y+0.1, y+0.5], color=color, linewidth=2)
    ax.plot([x+0.3, x], [y+0.1, y+0.5], color=color, linewidth=2)
    ax.text(x, y-0.2, label, fontsize=9, ha='center', fontweight='bold')

# System boundary
system = FancyBboxPatch((2.5, 0.5), 9, 9, boxstyle="round,pad=0.3",
                         facecolor='#E8F4FD', edgecolor='#2196F3', linewidth=2)
ax.add_patch(system)

# Use case ellipses
ellipse = matplotlib.patches.Ellipse((x, y), 2.0, 0.8, facecolor='#FFF9C4',
                                      edgecolor='#F57F17', linewidth=1.5)
ax.add_patch(ellipse)
ax.text(x, y, label, fontsize=8, ha='center', va='center', fontweight='bold')

# Connections
ax.annotate('', xy=(target_x, target_y), xytext=(source_x, source_y),
            arrowprops=dict(arrowstyle='->', color='#4CAF50', lw=1.5))
```

## ERD (Entity Relationship Diagram)

```python
def draw_entity(ax, x, y, name, fields, color='#E3F2FD'):
    """fields: list of (field_name, is_primary_key)"""
    width = 3.2
    header_h = 0.6
    field_h = 0.35 * len(fields)
    total_h = header_h + field_h
    
    # Header
    header = FancyBboxPatch((x, y), width, header_h, boxstyle="round,pad=0.05",
                            facecolor=color, edgecolor='#1565C0', linewidth=2)
    ax.add_patch(header)
    ax.text(x + width/2, y + header_h/2, name, fontsize=9, fontweight='bold',
            ha='center', va='center', color='#1565C0')
    
    # Fields
    for i, (field, pk) in enumerate(fields):
        fy = y - (i+1) * 0.35
        prefix = '* ' if pk else '  '
        ax.text(x + 0.15, fy + 0.1, prefix + field, fontsize=7.5, va='center',
                fontfamily='monospace')
    
    # Border
    border = FancyBboxPatch((x, y - field_h), width, total_h, boxstyle="round,pad=0.05",
                            facecolor='none', edgecolor='#1565C0', linewidth=1.5)
    ax.add_patch(border)

# Relationships
ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle='->', color='#666', lw=1.5,
                           connectionstyle='arc3,rad=0.1'))
ax.text(mx, my, '1:N', fontsize=8, ha='center', color='#E65100', fontweight='bold')
```

## Wireframe (Phone Mockup)

```python
def draw_phone_frame(ax):
    phone = FancyBboxPatch((0.5, 0.5), 9, 13, boxstyle="round,pad=0.2",
                            facecolor='white', edgecolor='#333', linewidth=2)
    ax.add_patch(phone)
    ax.plot([0.5, 9.5], [12.5, 12.5], color='#CCC', linewidth=1)  # status bar

def draw_header(ax, y, text, color='#4CAF50'):
    header = FancyBboxPatch((1, y), 8, 1.2, boxstyle="round,pad=0.1",
                             facecolor=color, edgecolor='#2E7D32')
    ax.add_patch(header)
    ax.text(5, y+0.6, text, fontsize=10, ha='center', color='white', fontweight='bold')

def draw_card(ax, x, y, w, h, color='#FAFAFA'):
    card = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                           facecolor=color, edgecolor='#DDD')
    ax.add_patch(card)
```

## Site Map

```python
def draw_box(ax, x, y, text, color='#E3F2FD', width=2.2, height=0.6):
    box = FancyBboxPatch((x-width/2, y-height/2), width, height,
                         boxstyle="round,pad=0.1",
                         facecolor=color, edgecolor='#1565C0', linewidth=1.5)
    ax.add_patch(box)
    ax.text(x, y, text, fontsize=8, ha='center', va='center', fontweight='bold')

# Connections
ax.plot([parent_x, child_x], [parent_y, child_y], color='#1565C0', lw=1.5)
```

## Embedding in DOCX

```python
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# Add image
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run()
run.add_picture('diagram.png', width=Inches(5.0))

# Add caption
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Gambar 2.1 Use Case Diagram')
run.font.size = Pt(10)
run.italic = True
```

## Tips

- Use `figsize=(14, 10)` for Use Case/ERD, `(18, 8)` for Wireframes, `(14, 8)` for Site Map
- Always `plt.tight_layout()` before save
- Save with `dpi=200, bbox_inches='tight', facecolor='white'`
- Use `matplotlib.use('Agg')` for headless environments
- ERD: 3.5 width per entity, 0.35 height per field
