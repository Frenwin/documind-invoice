"""
NLP Extraction Pipeline — extracts structured invoice fields from raw OCR text.
Uses spaCy for NER + custom regex patterns for financial fields.
"""

import re
from typing import Optional, List, Dict
from datetime import datetime

from app.models.invoice import (
    ExtractedData, VendorInfo, BuyerInfo,
    InvoiceDates, LineItem, InvoiceAmounts,
)
from app.services.nlp.patterns import PATTERNS
from app.services.nlp import ner as ner_module
from app.utils.logger import get_logger

logger = get_logger(__name__)

_nlp = None
_nlp_loaded = False


def _get_nlp():
    global _nlp, _nlp_loaded
    if _nlp_loaded:
        return _nlp
    _nlp_loaded = True
    try:
        import spacy
        _nlp = spacy.load("en_core_web_sm")
    except ImportError:
        logger.warning("spaCy not installed. NER features disabled. Fix: pip install -U numpy && pip install --force-reinstall spacy thinc")
    except OSError:
        logger.warning("spaCy model not found. Run: python -m spacy download en_core_web_sm")
    except Exception as e:
        logger.warning(f"spaCy failed to load ({e}). NER features disabled.")
    return _nlp

# Words that should never be accepted as a vendor/buyer name
_NAME_BLACKLIST = frozenset([
    "subtotal", "total", "produk", "bayar", "transfer", "kasir", "order",
    "table", "nama", "jenis", "waktu", "terbayar", "dicetak", "akses",
    "wifi", "password", "instagram", "terima", "kasih", "duduk", "pulang",
    "kami", "grand", "amount", "tagihan", "harga", "diskon", "discount",
    "invoice", "faktur", "nota", "kwitansi", "receipt",
])

# Indonesian month names → number
_ID_MONTHS = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6,
    "jul": 7, "agu": 8, "agt": 8, "sep": 9, "okt": 10, "nov": 11, "des": 12,
}


class InvoiceExtractor:
    """
    Extracts structured data from raw invoice text.

    Pipeline:
        raw_text
          → normalize text
          → regex extraction (invoice number, dates, amounts, bank info)
          → spaCy NER + custom NER (organization names, addresses)
          → line item parsing (table + pipe formats)
          → confidence scoring
    """

    @staticmethod
    def _is_valid_name(name: str) -> bool:
        """Reject strings that are clearly financial labels, not entity names."""
        if not name or len(name.strip()) < 3:
            return False
        lower = name.lower()
        return not any(kw in lower for kw in _NAME_BLACKLIST)

    @staticmethod
    def _extract_header_name(text: str) -> Optional[str]:
        """
        Receipts typically have the business name in the first 1–3 lines.
        Return the first short, clean, digit-free line as a candidate.
        """
        for line in text.split("\n")[:6]:
            line = line.strip()
            if len(line) < 4 or len(line) > 60:
                continue
            if re.search(r"[\d@|=]", line):
                continue
            if re.match(r"(?i)^(jl\.|jalan|tel|phone|fax|www|http|akses|wifi|password)", line):
                continue
            if re.search(r"(?i)(subtotal|total|kasir|waktu|order|bayar|terima|duduk|pulang)", line):
                continue
            return line
        return None

    def extract(self, raw_text: str, ocr_confidence: float = 0.0) -> ExtractedData:
        text = self._normalize(raw_text)
        nlp = _get_nlp()
        doc = nlp(text[:100_000]) if nlp else None

        extracted = ExtractedData(
            raw_text=raw_text,
            invoice_number=self._extract_invoice_number(text),
            vendor=self._extract_vendor(text, doc),
            buyer=self._extract_buyer(text, doc),
            dates=self._extract_dates(text),
            amounts=self._extract_amounts(text),
            line_items=self._extract_line_items(text),
        )
        extracted.extraction_confidence = self._compute_confidence(extracted, ocr_confidence)

        logger.info(
            f"Extraction complete — "
            f"invoice #{extracted.invoice_number}, "
            f"total {extracted.amounts.total}, "
            f"confidence {extracted.extraction_confidence:.2%}"
        )
        return extracted

    # ── Normalization ─────────────────────────────────────────────────────────

    def _normalize(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    # ── Invoice Number ────────────────────────────────────────────────────────

    def _extract_invoice_number(self, text: str) -> Optional[str]:
        for pattern in PATTERNS["invoice_number"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    # ── Vendor ────────────────────────────────────────────────────────────────

    def _extract_vendor(self, text: str, doc) -> VendorInfo:
        vendor = VendorInfo()

        # 1. Regex: explicit "From:" / "Vendor:" labels + business type prefixes
        for pattern in PATTERNS["vendor_name"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                candidate = match.group(1).strip()
                if self._is_valid_name(candidate):
                    vendor.name = candidate
                    break

        # 2. Fallback: first PT./CV./Warkop company via custom NER
        if not vendor.name:
            names = ner_module.extract_company_names(text)
            for n in names:
                if self._is_valid_name(n):
                    vendor.name = n
                    break

        # 3. Fallback: spaCy ORG entity (filtered by blacklist)
        if not vendor.name and doc:
            for ent in doc.ents:
                if ent.label_ == "ORG" and self._is_valid_name(ent.text):
                    vendor.name = ent.text
                    break

        # 4. Last resort: first clean line of text (receipt header pattern)
        if not vendor.name:
            vendor.name = self._extract_header_name(text)

        # Address
        for pattern in PATTERNS["vendor_address"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                vendor.address = match.group(0).strip()
                break
        if not vendor.address:
            addresses = ner_module.extract_addresses(text)
            if addresses:
                vendor.address = addresses[0]

        vendor.tax_id = ner_module.extract_npwp(text) or self._extract_tax_id(text)
        vendor.email  = self._extract_email(text)
        vendor.phone  = self._extract_phone(text)

        return vendor

    # ── Buyer ─────────────────────────────────────────────────────────────────

    def _extract_buyer(self, text: str, doc) -> BuyerInfo:
        buyer = BuyerInfo()

        for pattern in PATTERNS["buyer_name"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                buyer.name = match.group(1).strip()
                break

        # Address — look for second address block if vendor already took the first
        addresses = ner_module.extract_addresses(text)
        if len(addresses) > 1:
            buyer.address = addresses[1]

        # Buyer tax ID (look for second NPWP occurrence)
        all_npwp = re.findall(
            r"\d{2}[.\- ]\d{3}[.\- ]\d{3}[.\- ]\d-\d{3}[.\- ]\d{3}", text
        )
        if len(all_npwp) > 1:
            buyer.tax_id = all_npwp[1].strip()

        return buyer

    # ── Dates ─────────────────────────────────────────────────────────────────

    def _extract_dates(self, text: str) -> InvoiceDates:
        dates = InvoiceDates()
        for pattern in PATTERNS["invoice_date"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                dates.issued = self._normalize_date(match.group(1))
                break
        for pattern in PATTERNS["due_date"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                dates.due = self._normalize_date(match.group(1))
                break
        return dates

    def _normalize_date(self, date_str: str) -> Optional[str]:
        date_str = date_str.strip()

        # Handle Indonesian month names (e.g. "15 Januari 2024")
        lower = date_str.lower()
        for id_month, num in _ID_MONTHS.items():
            if id_month in lower:
                date_str = re.sub(id_month, f"{num:02d}", lower, flags=re.IGNORECASE)
                break

        formats = [
            "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y-%m-%d",
            "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y",
            "%d %B %Y", "%B %d, %Y", "%d %b %Y",
            "%d %m %Y", "%d %m %y",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return date_str

    # ── Amounts ───────────────────────────────────────────────────────────────

    def _extract_amounts(self, text: str) -> InvoiceAmounts:
        amounts = InvoiceAmounts()

        amounts.total    = self._first_amount(text, PATTERNS["total_amount"])
        amounts.subtotal = self._first_amount(text, PATTERNS["subtotal"])
        amounts.tax      = self._first_amount(text, PATTERNS["tax_amount"])
        amounts.discount = self._first_amount(text, PATTERNS["discount"])

        # Tax rate
        for pattern in PATTERNS["tax_rate"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    amounts.tax_rate = float(match.group(1).replace(",", "."))
                except ValueError:
                    pass
                break

        # Infer missing values
        if amounts.subtotal and amounts.tax and not amounts.total:
            amounts.total = round(amounts.subtotal + amounts.tax, 2)
        if amounts.total and amounts.tax and not amounts.subtotal:
            amounts.subtotal = round(amounts.total - amounts.tax, 2)

        # Currency detection
        if re.search(r"Rp\.?\s*[\d,.]|IDR", text, re.IGNORECASE):
            amounts.currency = "IDR"
        elif re.search(r"\$\s*[\d,.]|USD", text):
            amounts.currency = "USD"
        elif re.search(r"€\s*[\d,.]|EUR", text):
            amounts.currency = "EUR"
        elif re.search(r"£\s*[\d,.]|GBP", text):
            amounts.currency = "GBP"

        return amounts

    def _first_amount(self, text: str, patterns: list) -> Optional[float]:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                val = self._parse_amount(match.group(1))
                if val is not None:
                    return val
        return None

    @staticmethod
    def _parse_amount(val: str) -> Optional[float]:
        """
        Robustly parse a numeric string that may be IDR or USD formatted.

        IDR:  15.000.000     → 15000000
              15.000.000,00  → 15000000.00
        USD:  15,000,000     → 15000000
              15,000,000.50  → 15000000.50
        """
        if not val:
            return None

        val = re.sub(r"[Rp$€£\s]", "", val).strip()
        val = re.sub(r"[,-]+$", "", val)  # trailing ,- or ,-

        if not val:
            return None

        dot_count   = val.count(".")
        comma_count = val.count(",")

        try:
            if dot_count == 0 and comma_count == 0:
                return float(val)

            if dot_count > 1 and comma_count == 0:
                # 15.000.000  → IDR thousands
                return float(val.replace(".", ""))

            if comma_count > 1 and dot_count == 0:
                # 15,000,000  → US thousands
                return float(val.replace(",", ""))

            if dot_count > 0 and comma_count > 0:
                last_dot   = val.rfind(".")
                last_comma = val.rfind(",")
                if last_comma > last_dot:
                    # 15.000.000,50  → IDR (comma = decimal)
                    return float(val.replace(".", "").replace(",", "."))
                else:
                    # 15,000,000.50  → US (dot = decimal)
                    return float(val.replace(",", ""))

            if dot_count == 1 and comma_count == 0:
                after_dot = val.split(".")[1]
                if len(after_dot) == 3 and after_dot.isdigit():
                    # 15.000  → thousands separator (IDR)
                    return float(val.replace(".", ""))
                return float(val)

            if comma_count == 1 and dot_count == 0:
                after_comma = val.split(",")[1]
                if len(after_comma) == 3 and after_comma.isdigit():
                    # 15,000  → US thousands
                    return float(val.replace(",", ""))
                # 15000,50  → IDR decimal
                return float(val.replace(",", "."))

        except ValueError:
            pass

        return None

    # ── Line Items ────────────────────────────────────────────────────────────

    def _extract_line_items(self, text: str) -> List[LineItem]:
        items: List[LineItem] = []

        # Try tab/space-aligned format
        for match in re.finditer(PATTERNS["line_item_row"], text, re.IGNORECASE | re.MULTILINE):
            item = self._parse_line_item_match(match)
            if item:
                items.append(item)

        # Try pipe-delimited format if nothing found
        if not items:
            for match in re.finditer(PATTERNS["line_item_pipe"], text, re.IGNORECASE):
                item = self._parse_line_item_match(match)
                if item:
                    items.append(item)

        return items

    def _parse_line_item_match(self, match) -> Optional[LineItem]:
        try:
            desc  = match.group(1).strip()
            qty   = self._parse_amount(match.group(2))
            price = self._parse_amount(match.group(3))
            total = self._parse_amount(match.group(4))

            # Sanity check: skip footer rows
            if any(kw in desc.lower() for kw in ("total", "subtotal", "ppn", "vat", "grand")):
                return None
            if qty is None or qty <= 0 or price is None:
                return None

            return LineItem(
                description=desc,
                quantity=qty,
                unit_price=price,
                total=total or round((qty * price), 2),
            )
        except (ValueError, IndexError, AttributeError):
            return None

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _extract_tax_id(self, text: str) -> Optional[str]:
        for pattern in PATTERNS["tax_id"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _extract_email(self, text: str) -> Optional[str]:
        match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
        return match.group(0) if match else None

    def _extract_phone(self, text: str) -> Optional[str]:
        match = re.search(r"(\+?62[\s\-]?[\d\s\-]{7,15}|\b0[\d\s\-]{9,14}\b)", text)
        return match.group(1).strip() if match else None

    # ── Confidence scoring ────────────────────────────────────────────────────

    def _compute_confidence(self, data: ExtractedData, ocr_confidence: float) -> float:
        """
        Weighted field-presence score + OCR confidence.
        Partial credit: vendor address / tax ID / email add small bonuses.
        """
        weights: Dict[str, float] = {
            "invoice_number": 0.18,
            "vendor_name":    0.14,
            "total_amount":   0.18,
            "issued_date":    0.13,
            "line_items":     0.13,
            "tax_amount":     0.06,
            "buyer_name":     0.10,
            "due_date":       0.04,
            "vendor_tax_id":  0.02,
            "vendor_email":   0.02,
        }

        scores: Dict[str, float] = {
            "invoice_number": weights["invoice_number"] if data.invoice_number else 0.0,
            "vendor_name":    weights["vendor_name"]    if data.vendor.name else 0.0,
            "total_amount":   weights["total_amount"]   if data.amounts.total else 0.0,
            "issued_date":    weights["issued_date"]    if data.dates.issued else 0.0,
            "line_items":     weights["line_items"]     if data.line_items else 0.0,
            "tax_amount":     weights["tax_amount"]     if data.amounts.tax else 0.0,
            "buyer_name":     weights["buyer_name"]     if data.buyer.name else 0.0,
            "due_date":       weights["due_date"]       if data.dates.due else 0.0,
            "vendor_tax_id":  weights["vendor_tax_id"]  if data.vendor.tax_id else 0.0,
            "vendor_email":   weights["vendor_email"]   if data.vendor.email else 0.0,
        }

        field_score = sum(scores.values())
        return round(0.70 * field_score + 0.30 * ocr_confidence, 4)


# Singleton instance
invoice_extractor = InvoiceExtractor()
