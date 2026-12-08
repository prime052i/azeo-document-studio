"""Conservative typed-cell conversion under an explicitly selected source locale."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from math import isfinite
import re
from typing import Literal

Locale = Literal["en-US", "de-DE"]
UNITS = {"V", "mV", "kV", "A", "mA", "W", "kW", "Hz", "kHz", "Pa", "kPa", "MPa", "bar",
         "m", "mm", "cm", "km", "s", "ms", "kg", "g", "N", "Nm", "°C", "K", "Ω", "%"}
NUMBER = {
    "en-US": re.compile(r"(?P<sign>[+−-]?)(?P<integer>[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.(?P<fraction>[0-9]+))?(?P<exp>[eE][+−-]?[0-9]{1,3})?"),
    "de-DE": re.compile(r"(?P<sign>[+−-]?)(?P<integer>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,(?P<fraction>[0-9]+))?(?P<exp>[eE][+−-]?[0-9]{1,3})?"),
}


@dataclass(frozen=True)
class Value:
    kind: str
    value: str | int | float | date
    number_format: str = "General"
    unit: str = ""
    reason: str = ""


def parse(value: str, locale: Locale) -> Value:
    if locale not in NUMBER:
        raise ValueError("Choose a supported Excel source locale")
    if not value:
        return Value("blank", value)
    literal = Value("text", value)
    if len(value)>128 or value != value.strip() or any(c in value for c in "\r\n\t"):
        return literal
    patterns = [(r"([0-9]{4})-([0-9]{2})-([0-9]{2})", (1,2,3),"yyyy-mm-dd"),
                (r"([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})",(3,1,2),"mm/dd/yyyy") if locale=="en-US" else
                (r"([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{4})",(3,2,1),"dd.mm.yyyy")]
    for pattern, order, fmt in patterns:
        if match := re.fullmatch(pattern,value):
            try:
                parsed = date(*(int(match.group(i)) for i in order))
            except ValueError:
                return literal
            if parsed >= date(1900,3,1):
                return Value("date", parsed, fmt)
            return literal
    raw, unit = value, ""
    if value.endswith("%"):
        raw, unit = value[:-1].rstrip(" "), "%"
    elif " " in value:
        raw, unit = value.rsplit(" ",1)
        if unit not in UNITS:
            return literal
    match = NUMBER[locale].fullmatch(raw)
    if not match:
        return literal
    group = "," if locale=="en-US" else "."
    digits = match["integer"].replace(group,"")
    if len(digits)>1 and digits.startswith("0"):
        return Value("text",value,reason="Leading zeroes preserved")
    fraction = match["fraction"] or ""
    token = (match["sign"]+digits+("."+fraction if fraction else "")+(match["exp"] or "")).replace("−","-")
    try:
        decimal = Decimal(token)
    except InvalidOperation:
        return literal
    if (decimal.is_zero() and decimal.is_signed() or len(decimal.as_tuple().digits)>15 or
            decimal.adjusted() < -307 or decimal.adjusted() > 307):
        return Value("text",value,reason="Value exceeds the lossless typing policy or represents signed zero")
    if unit=="%":
        decimal = decimal.scaleb(-2)
    number = float(decimal)
    if not isfinite(number) or Decimal(str(number)) != decimal or (decimal and decimal.adjusted() < -307):
        return Value("text",value,reason="Value exceeds the lossless typing policy")
    fmt = "#,##0" if group in match["integer"] else "0"
    fmt += ("."+"0"*len(fraction)) if fraction else ""
    if match["exp"]:
        fmt += "E+00"
    if unit:
        fmt += "%" if unit=="%" else f' "{unit}"'
    if match["sign"] == "+":
        fmt = f"+{fmt};-{fmt};+{fmt}"
    return Value("number", int(decimal) if decimal == decimal.to_integral() and abs(decimal)<10**15 else number,
                 fmt,unit)
