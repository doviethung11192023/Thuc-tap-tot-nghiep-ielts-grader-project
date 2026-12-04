"""Biến thể đáp án chuẩn IELTS cho Listening & Reading (ngày, giờ, số, chính tả Anh–Mỹ, gạch nối, tiền tệ)."""
import itertools
import re
import unicodedata
from typing import Optional

_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200d\u2060\ufeff]")
_THOUSANDS_RE = re.compile(r"\b(\d{1,3}(?:,\d{3})+)\b")
_SPACED_THOUSANDS_RE = re.compile(r"\b(\d{1,3}(?:\s+\d{3})+)\b")
_ORDINAL_DAY_RE = re.compile(r"^(\d{1,2})(?:st|nd|rd|th)$")
_NUMERIC_DATE_RE = re.compile(r"^(\d{1,2})[/\.](\d{1,2})$")
_TIME_RE = re.compile(r"^(\d{1,2})[:\.](\d{2})(?:\s*(a\.?m\.?|p\.?m\.?))?$")
_INT_HOUR_RE = re.compile(r"^(\d{1,2})$")
_CURRENCY_PREFIX_RE = re.compile(r"^([$£€])\s*([0-9][0-9,\s.]*)$")
_CURRENCY_SUFFIX_RE = re.compile(r"^([0-9][0-9,\s.]*)\s+(dollars?|pounds?|euros?)$")
_HYPHEN_NUMBER_RE = re.compile(
    r"^(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)-[a-z]+$"
)
_DIGIT_RE = re.compile(r"\d")

_MONTH_CANON: dict[str, tuple[int, str, tuple[str, ...]]] = {
    "january": (1, "jan", ("january", "jan")),
    "jan": (1, "jan", ("january", "jan")),
    "february": (2, "feb", ("february", "feb")),
    "feb": (2, "feb", ("february", "feb")),
    "march": (3, "mar", ("march", "mar")),
    "mar": (3, "mar", ("march", "mar")),
    "april": (4, "apr", ("april", "apr")),
    "apr": (4, "apr", ("april", "apr")),
    "may": (5, "may", ("may",)),
    "june": (6, "jun", ("june", "jun")),
    "jun": (6, "jun", ("june", "jun")),
    "july": (7, "jul", ("july", "jul")),
    "jul": (7, "jul", ("july", "jul")),
    "august": (8, "aug", ("august", "aug")),
    "aug": (8, "aug", ("august", "aug")),
    "september": (9, "sep", ("september", "sep", "sept")),
    "sep": (9, "sep", ("september", "sep", "sept")),
    "sept": (9, "sep", ("september", "sep", "sept")),
    "october": (10, "oct", ("october", "oct")),
    "oct": (10, "oct", ("october", "oct")),
    "november": (11, "nov", ("november", "nov")),
    "nov": (11, "nov", ("november", "nov")),
    "december": (12, "dec", ("december", "dec")),
    "dec": (12, "dec", ("december", "dec")),
}

_UNITS = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_NUM_TO_WORD = {
    0: "zero", 1: "one", 2: "two", 3: "three", 4: "four",
    5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
    10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
    15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen",
    20: "twenty", 30: "thirty", 40: "forty", 50: "fifty",
    60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety",
    100: "one hundred", 1000: "one thousand",
}

_UK_US_PAIRS: tuple[tuple[str, str], ...] = (
    ("centre", "center"), ("centres", "centers"),
    ("colour", "color"), ("colours", "colors"), ("coloured", "colored"), ("colourful", "colorful"),
    ("flavour", "flavor"), ("flavours", "flavors"), ("flavoured", "flavored"),
    ("behaviour", "behavior"), ("behaviours", "behaviors"), ("behavioural", "behavioral"),
    ("favour", "favor"), ("favours", "favors"), ("favourite", "favorite"), ("favourites", "favorites"),
    ("honour", "honor"), ("humour", "humor"), ("labour", "labor"), ("neighbour", "neighbor"),
    ("neighbours", "neighbors"), ("neighbourhood", "neighborhood"), ("rumour", "rumor"),
    ("programme", "program"), ("programmes", "programs"),
    ("organise", "organize"), ("organises", "organizes"), ("organised", "organized"),
    ("organising", "organizing"), ("organisation", "organization"), ("organisations", "organizations"),
    ("analyse", "analyze"), ("analysed", "analyzed"), ("analysing", "analyzing"),
    ("recognise", "recognize"), ("recognised", "recognized"),
    ("realise", "realize"), ("realised", "realized"),
    ("emphasise", "emphasize"), ("emphasised", "emphasized"),
    ("specialise", "specialize"), ("specialised", "specialized"),
    ("apologise", "apologize"), ("apologised", "apologized"),
    ("criticise", "criticize"), ("minimise", "minimize"), ("maximise", "maximize"),
    ("prioritise", "prioritize"), ("utilise", "utilize"), ("visualise", "visualize"),
    ("travelling", "traveling"), ("travelled", "traveled"), ("traveller", "traveler"),
    ("cancelled", "canceled"), ("cancelling", "canceling"),
    ("labelled", "labeled"), ("labelling", "labeling"),
    ("modelling", "modeling"), ("modelled", "modeled"),
    ("counsellor", "counselor"), ("counselling", "counseling"),
    ("jewellery", "jewelry"), ("catalogue", "catalog"), ("dialog", "dialogue"),
    ("metre", "meter"), ("metres", "meters"), ("kilometre", "kilometer"), ("kilometres", "kilometers"),
    ("litre", "liter"), ("litres", "liters"), ("theatre", "theater"), ("theatres", "theaters"),
    ("fibre", "fiber"), ("fibres", "fibers"), ("defence", "defense"), ("offence", "offense"),
    ("licence", "license"), ("practise", "practice"), ("grey", "gray"),
    ("cheque", "check"), ("tyre", "tire"), ("tyres", "tires"), ("kerb", "curb"),
    ("pyjamas", "pajamas"), ("fulfil", "fulfill"), ("enrol", "enroll"),
    ("enrolment", "enrollment"), ("instalment", "installment"),
    ("aluminium", "aluminum"), ("anaemia", "anemia"), ("paediatric", "pediatric"),
    ("artefact", "artifact"), ("artefacts", "artifacts"), ("ageing", "aging"),
    ("plough", "plow"), ("mould", "mold"), ("smoulder", "smolder"),
    ("encyclopaedia", "encyclopedia"), ("manoeuvre", "maneuver"),
)

_SPELLING_MAP: dict[str, set[str]] = {}
for _a, _b in _UK_US_PAIRS:
    _SPELLING_MAP.setdefault(_a, {_a, _b}).update((_a, _b))
    _SPELLING_MAP.setdefault(_b, {_a, _b}).update((_a, _b))

_CURRENCY_WORD_TO_SYMBOL = {
    "dollar": "$", "dollars": "$",
    "pound": "£", "pounds": "£",
    "euro": "€", "euros": "€",
}
_SYMBOL_TO_CURRENCY_WORDS = {
    "$": ("dollar", "dollars"),
    "£": ("pound", "pounds"),
    "€": ("euro", "euros"),
}


def clean_unicode_raw(raw: str) -> str:
    """Chuẩn hóa Unicode NFKC, xóa ký tự ẩn zero-width và dấu ngoặc/gạch thông minh."""
    cleaned = _ZERO_WIDTH_RE.sub("", unicodedata.normalize("NFKC", raw))
    return (
        cleaned.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )


def strip_internal_commas(form: str) -> str:
    """Xóa dấu phẩy phân cách giữa các từ (vd 'rural, impoverished'), giữ nguyên dấu phẩy hàng nghìn."""
    return re.sub(r"\s*,\s*(?!\d{3}\b)", " ", form).strip()


def _ordinal_day(day: int) -> str:
    if 11 <= day % 100 <= 13:
        return f"{day}th"
    return f"{day}{({1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th'))}"


def _int_to_words(n: int) -> list[str]:
    if n < 0 or n > 999:
        return []
    if n in _NUM_TO_WORD:
        out = [_NUM_TO_WORD[n]]
        if n == 100:
            out.append("a hundred")
        return out
    if n < 100:
        tens, unit = divmod(n, 10)
        t_word, u_word = _NUM_TO_WORD[tens * 10], _NUM_TO_WORD[unit]
        return [f"{t_word}-{u_word}", f"{t_word} {u_word}"]
    hundreds, rem = divmod(n, 100)
    prefix = f"{_NUM_TO_WORD[hundreds]} hundred"
    if rem == 0:
        return [prefix]
    return [f"{prefix} and {tail}" for tail in _int_to_words(rem)] + [f"{prefix} {tail}" for tail in _int_to_words(rem)]


def _word_to_int(phrase: str) -> Optional[int]:
    s = phrase.strip().lower().replace("-", " ")
    if not s:
        return None
    if s in _UNITS:
        return _UNITS[s]
    if s in _TENS:
        return _TENS[s]
    parts = [p for p in s.split() if p != "and"]
    if len(parts) == 2 and parts[0] in _TENS and parts[1] in _UNITS and 1 <= _UNITS[parts[1]] <= 9:
        return _TENS[parts[0]] + _UNITS[parts[1]]
    if len(parts) == 2 and parts[1] == "hundred" and parts[0] in _UNITS:
        return _UNITS[parts[0]] * 100
    if len(parts) in (3, 4) and parts[1] == "hundred" and parts[0] in _UNITS:
        tail = _word_to_int(" ".join(parts[2:]))
        if tail is not None and 0 <= tail < 100:
            return _UNITS[parts[0]] * 100 + tail
    return None


def _date_variants(form: str) -> set[str]:
    tokens = form.split()
    if len(tokens) != 2:
        return set()
    a, b = tokens
    day: Optional[int] = None
    month_info: Optional[tuple[int, str, tuple[str, ...]]] = None

    def _parse_day(tok: str) -> Optional[int]:
        if tok.isdigit():
            d = int(tok)
            return d if 1 <= d <= 31 else None
        m = _ORDINAL_DAY_RE.match(tok)
        if m:
            d = int(m.group(1))
            return d if 1 <= d <= 31 else None
        return None

    if a in _MONTH_CANON:
        month_info = _MONTH_CANON[a]
        day = _parse_day(b)
    elif b in _MONTH_CANON:
        month_info = _MONTH_CANON[b]
        day = _parse_day(a)
    if day is None or month_info is None:
        return set()

    m_num, _, m_names = month_info
    day_strs = {str(day), _ordinal_day(day)}
    if day < 10:
        day_strs.add(f"0{day}")
    out: set[str] = set()
    for d_str in day_strs:
        for m_str in m_names:
            out.add(f"{d_str} {m_str}")
            out.add(f"{m_str} {d_str}")
    for sep in ("/", "."):
        out.add(f"{day}{sep}{m_num}")
        out.add(f"{day}{sep}{m_num:02d}")
        if day < 10:
            out.add(f"{day:02d}{sep}{m_num:02d}")
            out.add(f"{day:02d}{sep}{m_num}")
    return out


def _period_variants(period: Optional[str]) -> tuple[str, ...]:
    if not period:
        return ("",)
    p = period.replace(".", "").lower()
    if p == "pm":
        return ("pm", "p.m.", "p.m")
    if p == "am":
        return ("am", "a.m.", "a.m")
    return ("",)


def _time_variants(form: str, implied_period: Optional[str] = None) -> set[str]:
    out: set[str] = set()
    tm = _TIME_RE.match(form)
    if tm:
        hour, minute, explicit_p = int(tm.group(1)), tm.group(2), tm.group(3)
        if not (0 <= hour <= 24 and 0 <= int(minute) <= 59):
            return out
        periods = _period_variants(explicit_p)
        if not explicit_p and implied_period in ("am", "pm"):
            periods = ("",) + _period_variants(implied_period)
        for sep in (":", "."):
            base = f"{hour}{sep}{minute}"
            for p in periods:
                if p:
                    out.add(f"{base} {p}")
                    out.add(f"{base}{p}")
                else:
                    out.add(base)
        if minute == "00" and not explicit_p:
            out.add(str(hour))
        return out

    ih = _INT_HOUR_RE.match(form)
    if ih:
        hour = int(ih.group(1))
        if 1 <= hour <= 24:
            for sep in (":", "."):
                out.add(f"{hour}{sep}00")
    return out


def _thousands_and_number_variants(form: str) -> set[str]:
    out: set[str] = set()
    if _THOUSANDS_RE.search(form):
        out.add(_THOUSANDS_RE.sub(lambda m: m.group(1).replace(",", ""), form))
        out.add(_THOUSANDS_RE.sub(lambda m: m.group(1).replace(",", " "), form))
    if _SPACED_THOUSANDS_RE.search(form):
        out.add(_SPACED_THOUSANDS_RE.sub(lambda m: m.group(1).replace(" ", ""), form))
        out.add(_SPACED_THOUSANDS_RE.sub(lambda m: m.group(1).replace(" ", ","), form))

    # Whole number <-> word variants (single numeric token or embedded token)
    if form.isdigit() and 0 <= int(form) <= 999:
        out.update(_int_to_words(int(form)))
    else:
        parsed = _word_to_int(form)
        if parsed is not None:
            out.add(str(parsed))
            out.update(_int_to_words(parsed))
        tokens = form.split()
        if 2 <= len(tokens) <= 4:
            per_tok: list[list[str]] = []
            changed = False
            for tok in tokens:
                opts = [tok]
                if tok.isdigit() and 0 <= int(tok) <= 999:
                    opts.extend(_int_to_words(int(tok)))
                    changed = True
                else:
                    val = _word_to_int(tok)
                    if val is not None:
                        opts.append(str(val))
                        changed = True
                per_tok.append(list(dict.fromkeys(opts)))
            if changed:
                for combo in itertools.product(*per_tok):
                    out.add(" ".join(combo))
    return out


def _spelling_and_hyphen_variants(form: str) -> set[str]:
    tokens = form.split()
    if not tokens:
        return set()
    per_tok: list[list[str]] = []
    changed = False
    for tok in tokens:
        opts = [tok]
        if tok in _SPELLING_MAP:
            opts.extend(sorted(_SPELLING_MAP[tok]))
            changed = True
        if "-" in tok:
            opts.append(tok.replace("-", " "))
            if not _HYPHEN_NUMBER_RE.match(tok):
                opts.append(tok.replace("-", ""))
            changed = True
        per_tok.append(list(dict.fromkeys(opts)))
    if not changed:
        return set()
    return {" ".join(combo) for combo in itertools.product(*per_tok)}


def _currency_variants(form: str) -> set[str]:
    out: set[str] = set()
    cm = _CURRENCY_PREFIX_RE.match(form)
    if cm:
        sym, amt_raw = cm.group(1), cm.group(2).strip()
        amounts = {amt_raw} | _thousands_and_number_variants(amt_raw)
        amounts = {a for a in amounts if _DIGIT_RE.search(a)}
        for amt in amounts:
            out.add(f"{sym}{amt}")
            out.add(f"{sym} {amt}")
            sing, plur = _SYMBOL_TO_CURRENCY_WORDS[sym]
            out.add(f"{amt} {sing}")
            out.add(f"{amt} {plur}")
        return out

    sm = _CURRENCY_SUFFIX_RE.match(form)
    if sm:
        amt_raw, word = sm.group(1).strip(), sm.group(2).lower()
        sym = _CURRENCY_WORD_TO_SYMBOL[word]
        amounts = {amt_raw} | _thousands_and_number_variants(amt_raw)
        amounts = {a for a in amounts if _DIGIT_RE.search(a)}
        for amt in amounts:
            out.add(f"{amt} {word}")
            out.add(f"{sym}{amt}")
            out.add(f"{sym} {amt}")
    return out


def implied_time_period_from_context(blank_context: Optional[str]) -> Optional[str]:
    """Suy ra buổi sáng/tối (am/pm) nếu ngữ cảnh chỗ trống nói rõ nhưng không in sẵn AM/PM."""
    if not blank_context:
        return None
    low = clean_unicode_raw(blank_context).lower()
    if has_printed_time_unit(blank_context):
        return None
    if re.search(r"\b(night|midnight|evening|afternoon)\b", low):
        return "pm"
    if re.search(r"\b(morning|noon)\b", low):
        return "am"
    return None


def has_printed_time_unit(blank_context: Optional[str]) -> bool:
    if not blank_context:
        return False
    return bool(re.search(r"\{\{\d+\}\}\s*(?:a\.?m\.?|p\.?m\.?)\b", blank_context, re.IGNORECASE))


def has_printed_currency_prefix(blank_context: Optional[str]) -> bool:
    if not blank_context:
        return False
    return bool(re.search(r"[$£€]\s*\{\{\d+\}\}", blank_context))


def expand_accepted_variants(
    base_forms: set[str],
    implied_period: Optional[str] = None,
) -> set[str]:
    """Mở rộng tập đáp án chuẩn IELTS từ tập chuẩn hóa gốc."""
    expanded = set(base_forms)
    for form in list(base_forms):
        no_comma = strip_internal_commas(form)
        if no_comma and no_comma != form:
            expanded.add(no_comma)

        for candidate in (form, no_comma):
            if not candidate:
                continue
            expanded.update(_date_variants(candidate))
            expanded.update(_time_variants(candidate, implied_period=implied_period))
            expanded.update(_thousands_and_number_variants(candidate))
            expanded.update(_spelling_and_hyphen_variants(candidate))
            expanded.update(_currency_variants(candidate))

        if form == "not-given":
            expanded.add("not given")
    expanded.discard("")
    return expanded


def user_answer_equivalent_forms(answer: str) -> set[str]:
    """Tạo dạng đối xứng phía thí sinh (dấu phẩy nội bộ, đóng dấu gạch nối, viết lại giờ a.m./p.m.)."""
    candidates = {answer}
    no_comma = strip_internal_commas(answer)
    if no_comma:
        candidates.add(no_comma)
    if answer == "not-given":
        candidates.add("not given")
    if "-" in answer and " " not in answer and not _HYPHEN_NUMBER_RE.match(answer):
        candidates.add(answer.replace("-", ""))
    tm = _TIME_RE.match(answer)
    if tm and tm.group(3):
        p_norm = tm.group(3).replace(".", "").lower()
        candidates.add(f"{int(tm.group(1))}:{tm.group(2)} {p_norm}")
        candidates.add(f"{int(tm.group(1))}.{tm.group(2)} {p_norm}")
    return candidates
