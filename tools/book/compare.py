"""Say what differs between two editions of the book.

usage: compare.py <old.pdf> <new.pdf>

Compares the page count, page labels, bookmarks, the links of the schedule and the document information,
then the text of every page. After an edit to the answers only the pages of those answers should differ."""
import re
import sys

import pypdfium2 as pdfium
from pypdf import PdfReader


def squeeze(text):
    return re.sub(r"\s+", "", text)


def bookmarks(book, items):
    found = []
    for item in items:
        found += bookmarks(book, item) if isinstance(item, list) else [(item.title, book.get_destination_page_number(item))]
    return found


def links(book):
    numbers = [page.indirect_reference.idnum for page in book.pages]
    found = []
    for link in book.pages[0].get("/Annots", []):
        link = link.get_object()
        found.append((numbers.index(link["/Dest"][0].idnum), [round(float(value), 3) for value in link["/Rect"]]))
    return found


def compare(old_path, new_path):
    old, new = PdfReader(old_path), PdfReader(new_path)
    same = lambda a, b: "same" if a == b else "DIFFERENT"
    print(f"  pages {len(old.pages)} -> {len(new.pages)}, labels {same(old.page_labels, new.page_labels)}, "
          f"bookmarks {same(bookmarks(old, old.outline), bookmarks(new, new.outline))}, "
          f"links {same(links(old), links(new))}, information {same(dict(old.metadata), dict(new.metadata))}")
    a, b = pdfium.PdfDocument(old_path), pdfium.PdfDocument(new_path)
    changed = [i + 1 for i in range(min(len(a), len(b)))
               if squeeze(a[i].get_textpage().get_text_bounded()) != squeeze(b[i].get_textpage().get_text_bounded())]
    if not changed:
        print("  the text of every page is the same as before")
        return
    spans, start = [], changed[0]
    for page, following in zip(changed, changed[1:] + [None]):
        if following != page + 1:
            spans.append(str(start) if start == page else f"{start}-{page}")
            start = following
    print(f"  text differs on {len(changed)} pages of the file: " + ", ".join(spans))


if __name__ == "__main__":
    compare(sys.argv[1], sys.argv[2])
