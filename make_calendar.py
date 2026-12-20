import argparse
import calendar
from dataclasses import dataclass
from datetime import date, datetime

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen.canvas import Canvas

EMPTY_CELL_COLOR = HexColor("#aaaaaa")

# At time of writing, `letter` is a tuple: (612.0, 792.0)
PAGE_WIDTH, PAGE_HEIGHT = letter
MARGIN = 0.5 * inch

TITLE_FONT = "Helvetica-Bold"
TITLE_FONT_SIZE = 48
TITLE_BLOCK_HEIGHT = 56

HEADER_FONT = "Helvetica"
HEADER_FONT_SIZE = 16
HEADER_ROW_HEIGHT = 26

DAY_NUMBER_FONT = "Helvetica"
DAY_NUMBER_FONT_SIZE = 16
DAY_NUMBER_INSET_X = 4
DAY_NUMBER_INSET_Y = 18

SECTION_GAP = 10
GRID_LINE_WIDTH = 1.5

PRIOR_MONTH_WEEKS_SHOWN = 3
DAY_NAMES = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
DAYS_PER_WEEK = len(DAY_NAMES)
SUNDAY_FIRST_CALENDAR = calendar.Calendar(firstweekday=calendar.SUNDAY)

GRID_WIDTH = PAGE_WIDTH - 2 * MARGIN
CELL_WIDTH = GRID_WIDTH / DAYS_PER_WEEK


@dataclass
class MonthSection:
    title: str
    weeks: list[list[int]]


def parse_year_month(token: str) -> date:
    try:
        return datetime.strptime(token, "%Y-%m").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected yyyy-mm, got {token!r}")


def previous_month(the_month: date) -> date:
    # FUTURE: seems like python libraries would have something like this built in?
    if the_month.month == 1:
        return date(the_month.year - 1, 12, 1)
    return date(the_month.year, the_month.month - 1, 1)


def month_title(the_month: date) -> str:
    return f"{calendar.month_name[the_month.month]} {the_month.year}"


def sunday_first_weeks(the_month: date) -> list[list[int]]:
    return SUNDAY_FIRST_CALENDAR.monthdayscalendar(the_month.year, the_month.month)


def sections_for(the_month: date) -> list[MonthSection]:
    prior = previous_month(the_month)
    return [
        MonthSection(month_title(prior), sunday_first_weeks(
            prior)[-PRIOR_MONTH_WEEKS_SHOWN:]),
        MonthSection(month_title(the_month),
                     sunday_first_weeks(the_month)),
    ]


def week_row_height(sections: list[MonthSection]) -> float:
    total_week_rows = sum(len(section.weeks) for section in sections)
    fixed_height = (
        len(sections) * (TITLE_BLOCK_HEIGHT + HEADER_ROW_HEIGHT)
        + (len(sections) - 1) * SECTION_GAP
    )
    available_height = PAGE_HEIGHT - 2 * MARGIN - fixed_height
    return available_height / total_week_rows


def draw_title(canvas: Canvas, title: str, top: float) -> float:
    canvas.setFillColor(black)
    canvas.setFont(TITLE_FONT, TITLE_FONT_SIZE)
    baseline = top - TITLE_BLOCK_HEIGHT + \
        (TITLE_BLOCK_HEIGHT - TITLE_FONT_SIZE * 0.72) / 2
    canvas.drawCentredString(PAGE_WIDTH / 2, baseline, title)
    return top - TITLE_BLOCK_HEIGHT


def draw_header_row(canvas: Canvas, top: float) -> float:
    bottom = top - HEADER_ROW_HEIGHT
    canvas.setFont(HEADER_FONT, HEADER_FONT_SIZE)
    baseline = bottom + (HEADER_ROW_HEIGHT - HEADER_FONT_SIZE * 0.72) / 2
    for column, day_name in enumerate(DAY_NAMES):
        left = MARGIN + column * CELL_WIDTH
        canvas.setFillColor(white)
        canvas.rect(left, bottom, CELL_WIDTH,
                    HEADER_ROW_HEIGHT, stroke=1, fill=1)
        canvas.setFillColor(black)
        canvas.drawCentredString(left + CELL_WIDTH / 2, baseline, day_name)
    return bottom


def draw_day_cell(canvas: Canvas, left: float, bottom: float, height: float, day: int) -> None:
    canvas.setFillColor(white if day else EMPTY_CELL_COLOR)
    canvas.rect(left, bottom, CELL_WIDTH, height, stroke=1, fill=1)
    if day:
        canvas.setFillColor(black)
        canvas.setFont(DAY_NUMBER_FONT, DAY_NUMBER_FONT_SIZE)
        canvas.drawString(left + DAY_NUMBER_INSET_X, bottom +
                          height - DAY_NUMBER_INSET_Y, str(day))


def draw_weeks(canvas: Canvas, weeks: list[list[int]], top: float, row_height: float) -> float:
    for week in weeks:
        bottom = top - row_height
        for column, day in enumerate(week):
            draw_day_cell(canvas, MARGIN + column *
                          CELL_WIDTH, bottom, row_height, day)
        top = bottom
    return top


def draw_section(canvas: Canvas, section: MonthSection, top: float, row_height: float) -> float:
    top = draw_title(canvas, section.title, top)
    top = draw_header_row(canvas, top)
    return draw_weeks(canvas, section.weeks, top, row_height)


def write_calendar_pdf(the_month: date) -> str:
    output_path = f"{the_month:%Y-%m}.pdf"
    sections = sections_for(the_month)
    row_height = week_row_height(sections)

    canvas = Canvas(output_path, pagesize=letter)
    canvas.setStrokeColor(black)
    canvas.setLineWidth(GRID_LINE_WIDTH)
    top = PAGE_HEIGHT - MARGIN
    # Explanation of the minus sign where we SUBTRACT the gap (which seems backwards):
    #
    #  On a letter page:
    #    y = 792 is TOP
    #    y = 0 is BOTTOM
    #  moving down the page means decreasing y
    #
    # ReportLab uses PDF's native coordinate system, which puts the origin (0,0)
    # at the bottom-left of the page.
    for section in sections:
        top = draw_section(canvas, section, top, row_height) - SECTION_GAP
    canvas.showPage()
    canvas.save()
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Write a one-page letter-size PDF per month: the last weeks of "
        "the prior month above the full given month."
    )
    parser.add_argument("months", nargs="+",
                        type=parse_year_month, metavar="yyyy-mm")
    for the_month in parser.parse_args().months:
        print(write_calendar_pdf(the_month))


if __name__ == "__main__":
    main()
