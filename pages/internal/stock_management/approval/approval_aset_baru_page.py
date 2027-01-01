from playwright.sync_api import Locator, Page

from pages.base_page import BasePage


class ApprovalAsetBaruPage(BasePage):
    """Halaman Approval Aset Baru — Portal Internal BSN."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.PATH = "/internal/stock-management/approval/aset-baru"

        # === 1. FILTER ===
        self.kode_aset_input = self.page.get_by_test_id(
            "approval-aset-baru-filter-code-input"
        )
        self.terapkan_filter_btn = self.page.get_by_role(
            "button", name="Terapkan Filter"
        )

        # === 2. TABEL & POPUP ===
        self.table_rows = self.page.locator("tr.ant-table-row")
        self.setujui_confirm_btn = self.page.get_by_test_id(
            "approval-aset-baru-approve-confirm-button"
        )

    def filter_kode(self, kode: str):
        """Saring daftar pengajuan berdasarkan kode aset."""
        self.kode_aset_input.fill(kode)
        self.terapkan_filter_btn.click()

    def row_aset(self, kode: str) -> Locator:
        """Baris pengajuan milik satu kode aset."""
        # Cocok persis agar potongan kode tidak menunjuk baris aset lain
        return self.table_rows.filter(has=self.page.get_by_text(kode, exact=True))

    def setujui(self, kode: str):
        """Klik Setujui di baris aset lalu konfirmasi popup."""
        self.row_aset(kode).locator("[data-testid$='-approve-button']").click()
        self.setujui_confirm_btn.click()
