"""Bind the printed pages into the book.

usage: bind.py <folder> <front.pdf> <book.pdf>

The folder holds essays.pdf, plans.pdf, interviews.pdf, appendix.pdf and site.json, as build_book.py leaves
them. The book is the two front pages, six pages for each of the 35 days (essay, four plan pages, interview)
and the two appendix pages. This adds the page number at the foot of each day's pages, the page labels,
the bookmarks and the links from the 35-day schedule, then reads the book back and checks all of that."""
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.constants import PageLabelStyle
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, Fit, NameObject

TITLE = "강원교육을 생각하다"
SUBJECT = "35일 학습 계획표와 논술·기획·면접 예시답안 35제, 작은학교 핵심역량 구상형 연습 부록"
SOURCE = "강원교육 주요업무계획"
DAYS = 35
APPENDIX = 2 + 6 * DAYS  # index of the first appendix page
# The schedule on the first page has one row a day, and each row links to that day's first page (in points).
ROW_LEFT, ROW_RIGHT, FIRST_ROW_TOP, ROW_HEIGHT = 160.125, 450.207031, 720.79498, 18.9609375


def squeeze(text):
    return re.sub(r"\s+", "", text)


def first_page(day):
    """Index of the first page of a day, counting days from 0."""
    return 2 + 6 * day


def bind(work, front_path, dest):
    site = json.loads((work / "site.json").read_text(encoding="utf-8"))
    topics, extra = site["topics"], site["appendix"]
    front, essays, plans, interviews, appendix = (
        PdfReader(path, strict=True) for path in
        (front_path, work / "essays.pdf", work / "plans.pdf", work / "interviews.pdf", work / "appendix.pdf"))
    counts = [len(pdf.pages) for pdf in (front, essays, plans, interviews, appendix)]
    assert counts == [2, DAYS, 4 * DAYS, DAYS, 2] and len(topics) == DAYS, counts

    # The front pages are kept as finished pages, so a renamed topic would leave the schedule out of date.
    # (Read from a reader of its own: reading text from pages that are then copied changes the bytes written.)
    schedule = squeeze(PdfReader(front_path).pages[0].extract_text())
    stale = [topic["title"] for day, topic in enumerate(topics)
             if squeeze(f"{day + 1:02d} / {topic['title']} {6 * day + 1}~{6 * day + 6}") not in schedule]
    if stale:
        raise SystemExit("The 35-day schedule in front.pdf does not list these topics; redraw the front pages: "
                         + ", ".join(stale))

    book = PdfWriter()
    book.add_metadata({"/Title": TITLE, "/Subject": SUBJECT, "/Author": TITLE, "/Keywords": SOURCE})
    book.page_mode = "/UseOutlines"
    book.page_layout = "/OneColumn"
    for page in front.pages:
        book.add_page(page)

    # Page numbers of the 35 days: "-  N  -" at the foot in Helvetica, drawn after the page's own content.
    font = book._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")}))

    def stream(data):
        content = DecodedStreamObject()
        content.set_data(data.encode("ascii"))
        return book._add_object(content)

    save = stream("q\n")
    for day in range(DAYS):
        for k, printed in enumerate([essays.pages[day], *plans.pages[4 * day:4 * day + 4], interviews.pages[day]]):
            page = book.add_page(printed)
            number = 6 * day + k + 1
            page["/Resources"]["/Font"][NameObject("/StudyFolio")] = font
            x = float(page.mediabox.width) / 2 - (1.778 + .556 * len(str(number))) * 9.25 / 2
            y = 35.2 if k in (0, 5) else 22.5  # the foot of a plan page sits lower
            folio = stream("\nQ\nq\n0.23 0.32 0.39 rg\n"
                           f"BT /StudyFolio 9.25 Tf 1 0 0 1 {x:.2f} {y:.1f} Tm (-  {number}  -) Tj ET\nQ\n")
            drawn = page.raw_get("/Contents")
            parts = list(drawn.get_object()) if isinstance(drawn.get_object(), ArrayObject) else [drawn]
            page[NameObject("/Contents")] = ArrayObject([save, *parts, folio])
    book.append(appendix, import_outline=False)

    book.set_page_label(0, 1, style=PageLabelStyle.LOWERCASE_ROMAN, start=1)
    book.set_page_label(2, APPENDIX - 1, style=PageLabelStyle.DECIMAL, start=1)
    book.set_page_label(APPENDIX, APPENDIX + 1, style=PageLabelStyle.DECIMAL, prefix="부록 ", start=1)

    book.add_outline_item("35일 학습 계획표", 0, bold=True, fit=Fit.fit())
    book.add_outline_item("주간 복습 기록", 1, fit=Fit.fit())
    for day, topic in enumerate(topics):
        start, number = first_page(day), 6 * day + 1
        parent = book.add_outline_item(f"{day + 1:02d}   {topic['title']}", start, is_open=False, fit=Fit.fit())
        for name, target in ((f"논술   {number}쪽", start),
                             (f"기획   {number + 1}~{number + 4}쪽", start + 1),
                             (f"면접   {number + 5}쪽", start + 5)):
            book.add_outline_item(name, target, parent=parent, fit=Fit.fit())
        top = FIRST_ROW_TOP - ROW_HEIGHT * day
        row = (ROW_LEFT, round(top - ROW_HEIGHT, 7), ROW_RIGHT, round(top, 7))
        book.add_annotation(page_number=0, annotation=Link(
            rect=row, border=[0, 0, 0], target_page_index=start, fit=Fit.fit()))
    book.add_outline_item(f"면접 부록 1　{extra['title']}", APPENDIX, bold=True, fit=Fit.fit())
    book.add_outline_item("면접 부록 2　예시 답변과 역량별 의미", APPENDIX + 1, fit=Fit.fit())
    book.write(dest)
    check(dest)


def check(dest):
    """Read the book back: page count, labels, bookmarks and the 35 links of the schedule."""
    book = PdfReader(dest, strict=True)
    pages = book.pages
    assert len(pages) == APPENDIX + 2, len(pages)
    assert book.page_labels == ["i", "ii", *map(str, range(1, 6 * DAYS + 1)), "부록 1", "부록 2"]
    assert all(list(page.mediabox) == list(pages[0].mediabox) for page in pages)
    links = pages[0]["/Annots"]
    assert len(links) == DAYS
    for day, link in enumerate(links):
        assert link.get_object()["/Dest"][0].idnum == pages[first_page(day)].indirect_reference.idnum, day
    marks = book.outline
    assert len(marks) == 2 + 2 * DAYS + 2, len(marks)
    assert [book.get_destination_page_number(mark) for mark in marks[:2]] == [0, 1]
    for day in range(DAYS):
        start = first_page(day)
        assert book.get_destination_page_number(marks[2 + 2 * day]) == start
        assert [book.get_destination_page_number(mark) for mark in marks[3 + 2 * day]] == [start, start + 1, start + 5]
    assert [book.get_destination_page_number(mark) for mark in marks[-2:]] == [APPENDIX, APPENDIX + 1]
    print(f"  bound {len(pages)} pages with {2 + 4 * DAYS + 2} bookmarks and {len(links)} links")


if __name__ == "__main__":
    bind(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
