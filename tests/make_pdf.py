"""Builds a small text PDF for testing (no extra libraries needed)."""


def make_pdf(lines, per_page=45):
    esc = lambda s: s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    pages = [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [[""]]
    objs = {}
    n_pages = len(pages)
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(n_pages))
    objs[1] = "<< /Type /Catalog /Pages 2 0 R >>"
    objs[2] = f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>"
    font_id = 3 + 2 * n_pages
    for i, pg in enumerate(pages):
        pid, cid = 3 + 2 * i, 4 + 2 * i
        stream = "BT /F1 9 Tf 20 800 Td 12 TL\n" + "\n".join(f"({esc(l)}) '" for l in pg) + "\nET"
        objs[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 1200 842] "
                     f"/Contents {cid} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>")
        objs[cid] = f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream"
    objs[font_id] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    out = b"%PDF-1.4\n"
    offsets = {}
    for i in sorted(objs):
        offsets[i] = len(out)
        out += f"{i} 0 obj\n{objs[i]}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for i in sorted(objs):
        out += f"{offsets[i]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out
