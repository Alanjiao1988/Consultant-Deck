"""Architecture and operating-model exhibits for IT/AI consulting decks."""
from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from .consulting_shapes import PRIMARY, GRAY_TEXT, GRAY_2, GRAY_LINE, GRAY_FILL, WHITE, set_font, add_textbox, _solid, _line, _validate_region
from .design_tokens import font_size, spacing
from .text_metrics import text_height_cm


def capability_map(slide, domains, x, y, w, h):
    """Fit all domain labels and native cards before adding any shapes.

    Notes are short chart annotations; explicit paragraph breaks (a blank line)
    use the body-small role. No text is shortened or shrunk to satisfy capacity.
    """
    _validate_region(x, y, w, h, "capability_map")
    if not domains:
        raise ValueError("capability_map domains are required")
    max_caps = max(len(caps) for _, caps in domains)
    if max_caps == 0:
        raise ValueError("capability_map needs at least one capability")
    padding = spacing("node_padding")
    gap = spacing("node_gap")
    text_gap = spacing("text_padding")
    size = font_size("chart_label")
    dom_w = (w - gap * (len(domains) - 1)) / len(domains)
    usable_w = dom_w - 2 * padding
    if usable_w <= 0:
        raise ValueError("capability_map width leaves no text area after node gaps and padding")
    header_h = max(text_height_cm(str(domain), usable_w, size) for domain, _ in domains)
    cap_h = (h - header_h - gap * max_caps) / max_caps
    plans = []
    required_card_h = 0
    for domain, caps in domains:
        rows = []
        for cap, maturity, note in caps:
            cap_text = str(cap)
            note_text = "" if note is None else str(note)
            note_size = font_size("body_small") if "\n\n" in note_text.replace("\r\n", "\n") else size
            cap_text_h = text_height_cm(cap_text, usable_w, size)
            note_h = text_height_cm(note_text, usable_w, note_size) if note_text else 0
            content_h = cap_text_h + (text_gap + note_h if note_text else 0)
            required_card_h = max(required_card_h, content_h + 2 * padding)
            rows.append((cap_text, max(0, min(5, int(maturity))), note_text, cap_text_h, note_h, note_size))
        plans.append((str(domain), rows))
    if Cm(cap_h) < Cm(required_card_h):
        required_h = header_h + gap * max_caps + required_card_h * max_caps
        raise ValueError(f"capability_map height needs at least {required_h:.2f} cm for all labels and notes; "
                         "enlarge the region or split the map")

    fills = [WHITE, GRAY_FILL, "D6DEEC", "A9B9D6", "6C86B3", PRIMARY]
    for i, (domain, rows) in enumerate(plans):
        dx = x + i * (dom_w + gap)
        header = add_textbox(slide, domain, dx + padding, y, usable_w, header_h,
                             size, True, PRIMARY, PP_ALIGN.CENTER)
        text_boxes = [(header, size)]
        for j, (cap_text, m, note_text, cap_text_h, note_h, note_size) in enumerate(rows):
            cy = y + header_h + gap + j * (cap_h + gap)
            card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(dx), Cm(cy), Cm(dom_w), Cm(cap_h))
            card.adjustments[0] = 0.08
            _solid(card, fills[m])
            _line(card, GRAY_LINE, 0.5)
            color = WHITE if m >= 4 else GRAY_TEXT
            cap_box = add_textbox(slide, cap_text, dx + padding, cy + padding, usable_w,
                                  cap_text_h, size, True, color)
            text_boxes.append((cap_box, size))
            if note_text:
                note_box = add_textbox(slide, note_text, dx + padding, cy + padding + cap_text_h + text_gap,
                                       usable_w, note_h, note_size, color=color)
                text_boxes.append((note_box, note_size))
        for box, text_size in text_boxes:
            box.text_frame.auto_size = MSO_AUTO_SIZE.NONE
            paragraph = box.text_frame.paragraphs[0]
            paragraph.space_before = paragraph.space_after = Pt(0)
            paragraph.line_spacing = Cm(text_height_cm("", usable_w, text_size))


def layered_architecture(slide, layers, x, y, w, h):
    """Keep row labels and component text on the same vertical centerline."""
    _validate_region(x, y, w, h, "layered_architecture")
    if not layers:
        raise ValueError("layered_architecture layers are required")
    size = font_size("chart_label")
    padding = spacing("node_padding")
    layer_h = h / len(layers)
    if w < 4.2 + 0.25:
        raise ValueError("layered_architecture width cannot contain the row label")
    plans = []
    for layer, components in layers:
        label = str(layer)
        components = [str(component) for component in (components or [])]
        if text_height_cm(label, 4.2, size) > layer_h - 0.3:
            raise ValueError("layered_architecture row height cannot contain the full layer label; enlarge or split")
        comp_w = (w - 5.1 - 0.18 * (len(components) - 1)) / len(components) if components else 0
        if components:
            usable_w = comp_w - 2 * padding
            if usable_w <= 0:
                raise ValueError("layered_architecture component width leaves no text area after padding")
            if any(text_height_cm(component, usable_w, size) > layer_h - 0.36 - 2 * padding
                   for component in components):
                raise ValueError("layered_architecture component text exceeds the row height; enlarge or split")
        plans.append((label, components, comp_w))

    for i, (layer, components, comp_w) in enumerate(plans):
        ly = y + i * layer_h
        band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x), Cm(ly), Cm(w), Cm(layer_h - 0.08))
        _solid(band, "FFFFFF" if i % 2 == 0 else GRAY_FILL)
        _line(band, GRAY_LINE, 0.5)
        title = add_textbox(slide, layer, x + 0.25, ly + 0.15, 4.2, layer_h - 0.3,
                            size, True, PRIMARY, anchor=MSO_ANCHOR.MIDDLE)
        title.text_frame.auto_size = MSO_AUTO_SIZE.NONE
        title_p = title.text_frame.paragraphs[0]
        title_p.space_before = title_p.space_after = Pt(0)
        title_p.line_spacing = Cm(text_height_cm("", 4.2, size))
        if components:
            gap = 0.18
            for j, comp in enumerate(components):
                cx = x + 4.8 + j * (comp_w + gap)
                box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(cx), Cm(ly + 0.18), Cm(comp_w), Cm(layer_h - 0.36))
                box.adjustments[0] = 0.08
                _solid(box, "D6DEEC" if i == 0 else "FFFFFF")
                _line(box, GRAY_LINE, 0.5)
                tf = box.text_frame
                tf.word_wrap = True
                tf.auto_size = MSO_AUTO_SIZE.NONE
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Cm(padding)
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                p.space_before = p.space_after = Pt(0)
                p.line_spacing = title_p.line_spacing
                r = p.add_run(); r.text = comp
                set_font(r, size, False, GRAY_TEXT)


def hub_spoke_operating_model(slide, hub_items, spoke_items, x, y, w, h):
    hub_w = w * 0.36
    spoke_w = (w - hub_w - 1.2) / 2
    hub_x = x + spoke_w + 0.6
    hub = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(hub_x), Cm(y), Cm(hub_w), Cm(h))
    hub.adjustments[0] = 0.08
    _solid(hub, "D6DEEC"); _line(hub, PRIMARY, 1.0)
    add_textbox(slide, "Central CoE / Hub", hub_x + 0.25, y + 0.25, hub_w - 0.5, 0.5, 11, True, PRIMARY, PP_ALIGN.CENTER)
    cy = y + 1.1
    for item in hub_items:
        add_textbox(slide, f"– {item}", hub_x + 0.4, cy, hub_w - 0.8, 0.45, 9)
        cy += 0.5
    for side, sx, title, items in [("left", x, "Business spokes", spoke_items.get("business", [])), ("right", x + spoke_w + hub_w + 1.2, "Technology spokes", spoke_items.get("technology", []))]:
        spoke = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(sx), Cm(y + 0.8), Cm(spoke_w), Cm(h - 1.6))
        spoke.adjustments[0] = 0.08
        _solid(spoke, "FFFFFF"); _line(spoke, GRAY_LINE, 0.8)
        add_textbox(slide, title, sx + 0.25, y + 1.05, spoke_w - 0.5, 0.45, 10, True, GRAY_2, PP_ALIGN.CENTER)
        cy = y + 1.65
        for item in items:
            add_textbox(slide, f"– {item}", sx + 0.35, cy, spoke_w - 0.7, 0.45, 8.7)
            cy += 0.5
        x1, x2 = (sx + spoke_w, hub_x) if side == "left" else (hub_x + hub_w, sx)
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Cm(x1), Cm(y + h / 2), Cm(x2), Cm(y + h / 2))
        line.line.color.rgb = RGBColor.from_string(GRAY_LINE)
        line.line.width = Pt(1.0)
