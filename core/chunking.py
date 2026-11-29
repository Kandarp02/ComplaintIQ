def chunk_text(text, size=800, overlap=150):
    """Cut text into chunks of about `size` characters.
    Keeps paragraphs together where possible; each new chunk starts with the
    last `overlap` characters of the previous one so context isn't lost."""
    units = []
    for para in (p.strip() for p in text.split("\n")):
        if not para:
            continue
        if len(para) <= size:
            units.append(para)
        else:                                   # very long paragraph: slide a window
            step = size - overlap
            for i in range(0, len(para), step):
                units.append(para[i:i + size])

    chunks, current = [], ""
    for unit in units:
        if current and len(current) + len(unit) + 1 > size:
            chunks.append(current)
            current = current[-overlap:] + "\n" + unit
        else:
            current = (current + "\n" + unit) if current else unit
    if current.strip():
        chunks.append(current)
    return chunks