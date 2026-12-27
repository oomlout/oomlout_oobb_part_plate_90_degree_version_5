"""Draw the top and side through-hole pattern from one common end."""
from working_populate import dimensions, hole_map


def diagram(part):
    length = dimensions(part)["length_mm"]
    holes = hole_map(part)
    unit = min(8, 1040/length)
    x0 = 100
    span = length * unit
    width = max(610, int(span) + 150)
    x0 += (width - 150 - span) / 2
    right = x0 + span
    teal, ink, gold = "#00787c", "#193c40", "#b85a16"
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="438" viewBox="0 0 {width} 438" role="img" aria-labelledby="title description">',
             f'<title id="title">{length} mm beam, top and side hole centres</title>',
             '<desc id="description">Both faces are measured in millimetres from the paired end on the left. '
             'Teal circles are M6 holes. Orange circles are M3 holes.</desc>',
             f'<rect width="{width}" height="438" fill="#f8f7f2"/>',
             f'<g font-family="Arial, sans-serif" font-size="17" fill="{ink}">',
             f'<text x="24" y="34" font-weight="bold" font-size="21">OOBB  /  {length} mm beam</text>',
             f'<text x="{width-24}" y="34" text-anchor="end">Hole centres in mm</text>',
             f'<path d="M{x0:g} 67V365" stroke="{teal}" stroke-dasharray="4 4" stroke-width="2"/>',
             f'<text x="{x0:g}" y="61" text-anchor="middle" fill="{teal}" font-weight="bold">0</text>']
    for face, cy in (("Top", 136), ("Side", 296)):
        radius = part["corner_radius"]*unit if face == "Top" else 0
        lines += [f'<text x="{x0-16:g}" y="{cy+6}" text-anchor="end" font-weight="bold">{face}</text>',
                  f'<rect x="{x0:g}" y="{cy-7*unit:g}" width="{span:g}" height="{14*unit:g}" rx="{radius:g}" stroke="{ink}" stroke-width="2" fill="#e2eeeb"/>',
                  f'<path d="M{x0:g} {cy}H{right:g}" stroke="#86a6a5" stroke-dasharray="5 4"/>']
        for h in holes:
            if h["face"] != face:
                continue
            x = x0 + h["from_end_mm"]*unit
            r = h["diameter_mm"]*unit/2
            large = h["size"] == "M6"
            color = teal if large else gold
            end_y = cy-7*unit-6 if large else cy+7*unit+6
            label_y = end_y-5 if large else end_y+18
            start_y = cy-r if large else cy+r
            lines += [f'<path d="M{x:.4f} {start_y:g}V{end_y:g}" stroke="{color}" stroke-width="1.5"/>',
                      f'<circle data-face="{face}" data-size="{h["size"]}" cx="{x:.4f}" cy="{cy}" r="{r:.4f}" fill="white" stroke="{color}" stroke-width="2.5"/>',
                      f'<text x="{x:.4f}" y="{label_y:g}" text-anchor="middle" fill="{color}" font-weight="bold">{h["from_end_mm"]:g}</text>']
    lines += [f'<path d="M24 390H{width-24}" stroke="#cedbd8"/>',
              f'<text x="24" y="419" fill="{teal}" font-weight="bold">M6 / 6.5 mm</text>',
              f'<text x="174" y="419" fill="{gold}" font-weight="bold">M3 / 3.6 mm</text>',
              f'<text x="{width-24}" y="419" text-anchor="end">14 mm square section</text>', '</g>', '</svg>']
    return "\n".join(lines)+"\n"
