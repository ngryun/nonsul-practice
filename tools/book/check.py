"""Check that every page of the book carries the site's current text.

usage: check.py <book.pdf> <site.json>

site.json is what build_book.py reads from the site: each day's questions and answers, and the appendix.
Lists the pages where a title, a question, a paragraph, a character count or a plan line is missing,
and exits with 1 when there are any."""
import json
import re
import sys

import pypdfium2 as pdfium

PER_DAY = 8  # essay question, essay answer, plan question, four plan pages, interview
DRAFT_NAMES = ("2027 강원교육 주요업무계획안", "2027 강원교육 주요업무계획(안)")


def squeeze(text):
    return re.sub(r"\s+", "", text.replace("\ufffe", "").replace("\u00ad", ""))


def book_name(text, names=DRAFT_NAMES):
    """The book names the source plan without its year and "(안)"."""
    for name in names:
        text = text.replace(name, "강원교육 주요업무계획")
    return text


def check(book_path, site_path):
    book = pdfium.PdfDocument(book_path)
    with open(site_path, encoding="utf-8") as file:
        site = json.load(file)
    topics, extra = site["topics"], site["appendix"]
    if len(book) != 2 + PER_DAY * len(topics) + 2 or len(topics) != 35:
        print(f"{book_path}: {len(book)} pages for {len(topics)} topics")
        return 1
    texts = {}

    def text(page):
        if page not in texts:
            texts[page] = squeeze(book[page].get_textpage().get_text_bounded())
        return texts[page]

    missing = []

    def need(what, page, piece):
        if squeeze(piece) not in text(page):
            missing.append((page + 1, what, piece[:40]))

    for day, topic in enumerate(topics):
        sheet_page = 2 + PER_DAY * day
        essay_page, task_page, interview_page = sheet_page + 1, sheet_page + 2, sheet_page + 7
        for page, kind in ((sheet_page, "essay"), (task_page, "plan")):
            for piece in (topic["title"], topic[kind + "Question"], *topic[kind + "Sheet"]):
                need(f"{kind} sheet", page, piece)
        for page, kind in ((essay_page, "essay"), (interview_page, "interview")):
            answer = book_name(topic[kind])
            need(f"{kind} title", page, topic["title"])
            need(f"{kind} question", page, topic[kind + "Question"])
            for paragraph in answer.split("\n\n"):
                need(kind, page, paragraph)
            need(f"{kind} character count", page, f"공백·줄바꿈 포함 {len(answer):,}자")
        need("day of 35", essay_page, f"{day + 1:02d} / 35")
        for piece in topic["interviewPrompt"]:
            need("interview scene", interview_page, piece)
        for line in topic["outline"]:
            need("interview outline", interview_page, line)
        need("individual question", interview_page, topic["individual"])
        plan = "".join(text(page) for page in range(task_page + 1, task_page + 5))
        # The plan pages only drop the "(안)" form of the name, which is the one the plans use.
        lines = [line for line in book_name(topic["plan"], DRAFT_NAMES[1:]).split("\n") if line.strip()]
        lost = [line.strip() for line in lines if squeeze(line) not in plan]
        if lost:
            missing.append((task_page + 2, f"plan, {len(lost)} lines", lost[0][:40]))

    first, second = len(book) - 2, len(book) - 1
    for piece in [extra["title"], extra["context"], *extra["passage"], extra["question"]]:
        need("appendix", first, piece)
    for name, meaning in extra["competencies"]:
        need("appendix competency", second, name)
        need("appendix competency", second, meaning)
        # The first page asks the reader to recall the six competencies, so it must not show them.
        if squeeze(name) in text(first):
            missing.append((first + 1, "appendix shows an answer on the question page", name))
    for piece in [extra["answer"].replace("\n\n", ""), extra["alternative"], extra["individualQuestion"], extra["source"]]:
        need("appendix answer", second, piece)
    need("appendix character count", second, f"포함 {len(extra['answer'])}자")

    for page, what, piece in missing:
        print(f"  page {page}: {what}: {piece}")
    print(f"  {len(book)} pages checked against the site's text: " + (f"{len(missing)} problems" if missing else "all match"))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(check(sys.argv[1], sys.argv[2]))
