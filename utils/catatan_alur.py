"""Status dan bukti per langkah untuk test case alur (E2E)."""

import datetime
from contextlib import contextmanager
from pathlib import Path

import allure
from playwright.sync_api import Page


class CatatanAlur:
    """Mencatat PASSED / FAILED / BELUM DITES beserta screenshot tiap langkah."""

    def __init__(self, tc_id: str, nama_langkah: list):
        waktu = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.folder = Path("hasil") / tc_id / waktu
        self.folder.mkdir(parents=True, exist_ok=True)
        self.tc_id = tc_id
        self.nama_langkah = nama_langkah
        self.status = ["BELUM DITES"] * len(nama_langkah)
        self.alamat = [""] * len(nama_langkah)
        self.kode_aset = ""

    @contextmanager
    def langkah(self, nomor: int, *pages: Page):
        """Bungkus satu langkah; kegagalan tetap diteruskan setelah direkam."""
        with allure.step(f"Langkah {nomor} - {self.nama_langkah[nomor - 1]}"):
            try:
                yield
            except BaseException:
                self.status[nomor - 1] = "FAILED"
                self._rekam(nomor, pages)
                raise
            self.status[nomor - 1] = "PASSED"
            self._rekam(nomor, pages)

    def _rekam(self, nomor: int, pages: tuple):
        """Simpan screenshot dan URL sebagai bukti langkah."""
        for urutan, page in enumerate(pages, start=1):
            gambar = self.folder / f"langkah{nomor}_{urutan}.png"
            page.screenshot(path=gambar)
            allure.attach.file(
                gambar, name=gambar.stem, attachment_type=allure.attachment_type.PNG
            )
        self.alamat[nomor - 1] = " , ".join(page.url for page in pages)

    def simpan(self):
        """Tulis ringkasan hasil, termasuk langkah yang belum sempat dites."""
        baris = [f"{self.tc_id} | Kode aset: {self.kode_aset or '-'}"]
        for nomor, nama in enumerate(self.nama_langkah, start=1):
            i = nomor - 1
            baris.append(f"{nomor}. {self.status[i]} - {nama} | {self.alamat[i]}")
        teks = "\n".join(baris)
        (self.folder / "hasil.txt").write_text(teks, encoding="utf-8")
        allure.attach(teks, name="Hasil per langkah")
        print(f"\n{teks}\nBukti: {self.folder}")
