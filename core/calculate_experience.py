"""
Experience Calculator — computes total experience from structured date ranges.
"""
from datetime import datetime
from dateutil.relativedelta import relativedelta
import logging
import re
import calendar


def sanitize_date_string(date_str: str) -> str:
    """Normalize date string to YYYY-MM format; fix missing/zero months."""
    if not date_str:
        return ""
    parts = date_str.split("-")
    if len(parts) == 2:
        year, month = parts
        if month in {"00", "0", ""}:
            month = "01"
        return f"{year}-{month.zfill(2)}"
    elif len(parts) == 1:
        return f"{parts[0]}-01"
    return date_str


def parse_date(date_str: str, default_day: int = None) -> datetime:
    """Parse YYYY-MM or YYYY date string."""
    for fmt in ("%Y-%m", "%Y"):
        try:
            dt = datetime.strptime(date_str, fmt)
            if default_day is not None:
                return dt.replace(day=default_day)
            if fmt == "%Y":
                return dt.replace(month=1, day=1)
            return dt
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: '{date_str}'")


def parse_duration(duration_str: str) -> tuple[int, int]:
    """Parse '10 Years 3 Months' style string into (years, months)."""
    years, months = 0, 0
    year_match = re.search(r"(\d+)\s*(?:Year|Years)", duration_str, re.IGNORECASE)
    month_match = re.search(r"(\d+)\s*(?:Month|Months)", duration_str, re.IGNORECASE)
    if year_match:
        years = int(year_match.group(1))
    if month_match:
        months = int(month_match.group(1))
    return years, months


def calculate_experience_totals(experience_details: list, current_date: str = None) -> tuple[str, str]:
    """
    Calculate total experience from a list of experience dicts.

    Each dict should have: StartDate, EndDate (YYYY-MM or 'Present'), Duration.
    Returns (years_str, months_str) for the total.
    Also annotates each entry with an 'Experience' key (e.g. "2.3").
    """
    total_months = 0
    per_entry_months = []
    current = datetime.strptime(current_date, "%Y-%m-%d") if current_date else datetime.today()

    for job in experience_details:
        entry_months = 0
        try:
            start_str = sanitize_date_string(job.get("StartDate", "").strip())
            job["StartDate"] = start_str

            end_raw = job.get("EndDate", "").strip()
            if end_raw.lower() == "present":
                job["EndDate"] = "Present"
                end_str = "present"
            else:
                end_str = sanitize_date_string(end_raw)
                job["EndDate"] = end_str

            duration_str = job.get("Duration", "").strip()

            if start_str and end_str:
                start = parse_date(start_str, default_day=1)
                if end_str.lower() == "present":
                    end = current
                else:
                    year, month = map(int, end_str.split("-"))
                    last_day = calendar.monthrange(year, month)[1]
                    end = parse_date(end_str, default_day=last_day)

                if start > end:
                    raise ValueError("StartDate is after EndDate.")

                delta = relativedelta(end, start)
                months_count = delta.years * 12 + delta.months
                if delta.days >= 0:
                    months_count += 1
                entry_months = months_count
                total_months += months_count

            elif duration_str:
                years, months = parse_duration(duration_str)
                entry_months = years * 12 + months
                total_months += entry_months
            else:
                logging.warning(f"Skipping experience entry (no dates/duration): {job}")
                per_entry_months.append(0)
                continue

        except Exception as e:
            logging.warning(f"Skipping experience entry: {job} — {e}")
            per_entry_months.append(0)
            continue

        per_entry_months.append(entry_months)

    # Annotate each entry with its individual contribution
    for job, months in zip(experience_details, per_entry_months):
        yrs = months // 12
        rem = months % 12
        job["Experience"] = f"{yrs}.{rem}" if months > 0 else ""

    total_years = total_months // 12
    remaining_months = total_months % 12
    return str(total_years), str(remaining_months)
