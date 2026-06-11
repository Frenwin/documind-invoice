"""
Regex patterns for invoice field extraction.
Covers common invoice formats in English and Bahasa Indonesia.
"""

PATTERNS = {

    # ── Invoice Number ────────────────────────────────────────────────────────
    "invoice_number": [
        r"(?:Invoice|Inv|INVOICE)\s*(?:No\.?|Number|#|Nomor)?\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-\/\.]{2,30})",
        r"(?:No\.?\s*(?:Invoice|Faktur|Nota)|Nomor\s+(?:Invoice|Faktur))\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-\/\.]{2,30})",
        r"(?:Faktur|FAKTUR)\s*(?:No\.?|Nomor)?\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-\/\.]{2,30})",
        r"\b(INV[\-\/][A-Z0-9\-\/]{3,20})\b",
        r"\b(FKT[\-\/][A-Z0-9\-\/]{3,20})\b",
        r"(?:Nota|Kwitansi)\s*(?:No\.?)?\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-\/\.]{2,30})",
    ],

    # ── Vendor (Penjual / Supplier) ───────────────────────────────────────────
    "vendor_name": [
        r"(?:From|Dari|Vendor|Supplier|Issued\s+by|Penjual|Pembuat)[:\s]+([^\n]{3,60})",
        r"(?:PT\.?|CV\.?|UD\.?|PD\.?|Fa\.?)\s+([A-Z][^\n,]{2,50})",
        r"(?:Warkop|Warung|Toko|Resto(?:ran)?|Cafe|Kafe|Depot|RM\.?|Rumah\s+Makan|Hotel|Apotek|Klinik|Bengkel)\s+([A-Z][^\n,]{2,50})",
        r"(?:Nama\s+Perusahaan|Company\s+Name)\s*[:\-]\s*([^\n]{3,60})",
    ],

    "vendor_address": [
        r"(?:Alamat\s+Penjual|Vendor\s+Address)\s*[:\-]\s*([^\n]{5,120})",
        r"(?:Jl\.?|Jalan|Gang|Gg\.?)\s+[^\n]{5,100}",
    ],

    # ── Buyer (Pembeli / Customer) ────────────────────────────────────────────
    "buyer_name": [
        r"(?:\bTo\b|\bKepada\b|\bBill\s+To\b|\bSold\s+To\b|\bShip\s+To\b|\bCustomer\b|\bPembeli\b|\bPelanggan\b)\s*[:\-]?\s*([^\n]{3,60})",
        r"(?:Ditagihkan\s+(?:kepada|ke)|Dikirim\s+(?:kepada|ke))\s*[:\-]?\s*([^\n]{3,60})",
    ],

    "buyer_address": [
        r"(?:Alamat\s+Pembeli|Bill\s+To\s+Address|Delivery\s+Address)\s*[:\-]\s*([^\n]{5,120})",
    ],

    # ── Dates ─────────────────────────────────────────────────────────────────
    "invoice_date": [
        r"(?:Invoice\s+Date|Tanggal\s+(?:Invoice|Faktur)|Date|Tanggal|Tgl\.?)\s*[:\-]?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
        r"(?:Date|Tanggal|Tgl\.?)\s*[:\-]?\s*(\d{1,2}\s+\w+\s+\d{2,4})",
        r"(?:Waktu|Tgl\.?|Tanggal)\s*[:\-]?\s*(\d{1,2}\s+\w+\s+\d{2,4})(?:\s+\d{1,2}:\d{2})?",
        r"(?:Issued|Diterbitkan|Dibuat)\s*(?:on|pada)?\s*[:\-]?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
        r"(?:Issued|Diterbitkan)\s*[:\-]?\s*(\d{1,2}\s+\w+\s+\d{2,4})",
        r"(?:Tanggal|Date)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2})",
        r"(?:Terbayar|Dibayar)\s+(\d{1,2}\s+\w+\s+\d{2,4})",
    ],

    "due_date": [
        r"(?:Due\s+Date|Payment\s+Due|Jatuh\s+Tempo|Batas\s+(?:Waktu\s+)?(?:Bayar|Pembayaran)|Tempo\s+Pembayaran)\s*[:\-]?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
        r"(?:Due|Tempo|Tenggat)\s*[:\-]?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
        r"(?:Jatuh\s+Tempo|Due\s+Date)\s*[:\-]?\s*(\d{1,2}\s+\w+\s+\d{4})",
    ],

    # ── Amounts ───────────────────────────────────────────────────────────────
    "total_amount": [
        r"(?:\bGrand\s+Total\b|\bTotal\s+(?:Amount|Tagihan|Pembayaran|Harga|Bayar)\b|\bTOTAL\s+TAGIHAN\b|\bJumlah\s+Total\b)\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*|USD\s*|\$\s*|€\s*)?([\d.,]+)",
        r"(?:\bTotal\s+(?:Due|to\s+Pay)\b|\bJumlah\s+(?:yang\s+Harus\s+)?Dibayar(?:kan)?\b)\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
        r"(?<![a-zA-Z])(?:TOTAL|Total)\b\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*|USD\s*|\$\s*)?([\d.,]+)",
        r"(?:Rp\.?|IDR)\s*([\d.,]+)\s*(?:,-|\.-)?\s*$",
    ],

    "subtotal": [
        r"\bSubtotal\b\s+\d+\s+\w+\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
        r"(?:\bSub-?Total\b|\bSub\s+Total\b|\bDPP\b|\bDasar\s+Pengenaan\s+Pajak\b)\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
        r"(?:\bHarga\s+(?:Sebelum\s+Pajak|Pokok)\b|\bNet\s+Amount\b)\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
    ],

    "tax_amount": [
        r"(?:PPN|VAT|Tax|Pajak\s+(?:Pertambahan\s+Nilai)?)\s*(?:\d+\s*%\s*)?[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
        r"(?:Tax\s+Amount|Jumlah\s+Pajak|PPn\s+BM)\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
    ],

    "tax_rate": [
        r"(?:PPN|VAT|Tax|Pajak)\s*[:\-]?\s*(\d{1,2}(?:[.,]\d{1,2})?)\s*%",
        r"(\d{1,2})\s*%\s*(?:PPN|VAT|Tax|Pajak)",
    ],

    "discount": [
        r"(?:Discount|Diskon|Potongan\s+(?:Harga)?)\s*[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
        r"(?:Discount|Diskon)\s*(?:\d+\s*%\s*)?[:\-]?\s*(?:Rp\.?\s*|IDR\s*)?([\d.,]+)",
    ],

    # ── Tax IDs ───────────────────────────────────────────────────────────────
    "tax_id": [
        r"(?:NPWP|Tax\s+ID|Tax\s+Number|No\.?\s*Pajak)\s*[:\-]?\s*(\d{2}[.\- ]\d{3}[.\- ]\d{3}[.\- ]\d-\d{3}[.\- ]\d{3})",
        r"(?:NPWP)\s*[:\-]?\s*(\d{15,16})",
        r"(?:NIK|KTP)\s*[:\-]?\s*(\d{16})",
    ],

    # ── Payment Terms ─────────────────────────────────────────────────────────
    "payment_terms": [
        r"(?:Payment\s+Terms?|Syarat\s+Pembayaran|Terms?)\s*[:\-]?\s*([^\n]{3,40})",
        r"(?:NET\s*(\d+)|(\d+)\s+hari\s+(?:kerja\s+)?setelah\s+(?:faktur|invoice))",
    ],

    # ── Bank / Transfer Info ──────────────────────────────────────────────────
    "bank_name": [
        r"(?:Bank|BCA|BNI|BRI|Mandiri|CIMB|Permata|Danamon)\s*[:\-]?\s*([^\n]{3,40})",
        r"(?:Rekening|Account|No\.?\s*Rek(?:ening)?)\s*[:\-]?\s*([^\n]{3,40})",
    ],

    "account_number": [
        r"(?:No\.?\s*(?:Rekening|Account|Rek)|Account\s+No\.?)\s*[:\-]?\s*([\d\s\-]{6,25})",
    ],

    # ── Line Items ────────────────────────────────────────────────────────────
    # Format 1: description <whitespace> qty <whitespace> unit_price <whitespace> total
    "line_item_row": (
        r"^(.{5,60}?)\s{2,}"          # description (min 5 chars, lazy)
        r"(\d+(?:[.,]\d+)?)\s+"        # quantity
        r"(?:\w+\s+)?"                 # optional unit (pcs, kg, dll)
        r"([\d.,]{3,})\s+"            # unit price
        r"([\d.,]{3,})\s*$"           # total
    ),

    # Format 2: no. | description | qty | unit | unit_price | total (with pipe separators)
    "line_item_pipe": (
        r"\d+\s*\|\s*(.+?)\s*\|\s*(\d+(?:[.,]\d+)?)\s*\|\s*\w*\s*\|\s*([\d.,]+)\s*\|\s*([\d.,]+)"
    ),
}
