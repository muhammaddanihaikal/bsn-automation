import time
from urllib.parse import parse_qs, quote_plus, urlparse

from playwright.sync_api import Locator, Page, Response

from config import BASE_URL_EXTERNAL
from pages.base_page import BasePage


class AsetBaruExternalPage(BasePage):
    """Katalog dan detail Aset Baru — Portal External BSN (pengunjung)."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.PATH = "/aset-baru/"

        # === 1. KATALOG ===
        self.jumlah_hasil_text = self.page.get_by_text("Aset Baru Developer").first

        # === 2. DETAIL ===
        self.judul_detail = self.page.get_by_role("heading", level=1)
        # Label "Harga Aset" diikuti badge stok dulu, jadi ambil teks "Rp" pertama
        self.harga_detail = self.page.get_by_text("Harga Aset", exact=True).locator(
            "xpath=following::*[not(*) and starts-with(normalize-space(), 'Rp')][1]"
        )
        self.tidak_ditemukan_text = self.page.get_by_text(
            "Halaman yang kamu cari tidak ditemukan"
        )

    def cari(self, kata_kunci: str, timeout: float = 30000) -> Response:
        """Buka katalog dengan kata kunci dan kembalikan response daftar asetnya."""

        # Hanya response untuk kata kunci yang sama, bukan daftar lain di halaman itu
        def cocok(r: Response) -> bool:
            url = urlparse(r.url)
            query = parse_qs(url.query).get("query")
            return url.path.endswith("/external/asset") and query == [kata_kunci] and r.ok

        with self.page.expect_response(cocok, timeout=timeout) as response:
            self.page.goto(
                f"{BASE_URL_EXTERNAL}{self.PATH}?query={quote_plus(kata_kunci)}",
                timeout=timeout,
            )
        return response.value

    def daftar_kode(self, kata_kunci: str, timeout: float = 30000) -> list:
        """Kode semua aset hasil pencarian, setelah jumlahnya tampil di layar."""
        data = self.cari(kata_kunci, timeout).json()
        total, hits = data["estimated_total_hits"], data["hits"]
        # Hasil lebih dari satu halaman tidak bisa dipakai membuktikan aset tidak ada
        if total > len(hits):
            raise ValueError(f"Hasil {total} aset tidak termuat dalam 1 halaman")
        self.jumlah_hasil_text.filter(has_text=f"dari total {total} Aset").wait_for()
        return [hit["asset_code"] for hit in hits]

    def cari_sampai(
        self, kata_kunci: str, kode: str, tampil: bool, batas_detik=60
    ) -> bool:
        """Muat ulang katalog sampai aset muncul atau hilang; False bila lewat batas."""
        # Indeks pencarian External menyusul beberapa detik setelah publish/hentikan tayang
        batas = time.monotonic() + batas_detik
        while (sisa_ms := (batas - time.monotonic()) * 1000) > 0:
            if (kode in self.daftar_kode(kata_kunci, sisa_ms)) == tampil:
                return True
        return False

    def field_detail(self, label: str) -> Locator:
        """Nilai tepat di bawah satu label pada halaman detail."""
        return self.page.get_by_text(label, exact=True).locator(
            "xpath=following::*[not(*) and normalize-space()][1]"
        )

    def card_aset(self, kode: str) -> Locator:
        """Card katalog milik satu kode aset."""
        return self.page.locator("article").filter(has_text=f"Kode: {kode}")

    def buka_detail(self, kode: str, judul_unit: str):
        """Buka halaman detail lewat judul unit di card aset."""
        self.card_aset(kode).get_by_role("link", name=judul_unit, exact=True).click()
        self.page.wait_for_url("**/detail-asset-jual/**")
