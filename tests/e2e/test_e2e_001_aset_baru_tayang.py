import re

import allure
import pytest
from playwright.sync_api import Browser, Page, expect

from pages.external.aset_baru_page import AsetBaruExternalPage
from pages.internal.stock_management.approval.approval_aset_baru_page import (
    ApprovalAsetBaruPage,
)
from pages.internal.stock_management.aset_baru.asset_baru_list_page import (
    AssetBaruListPage,
)
from pages.internal.stock_management.aset_baru.create_asset_baru_page import (
    CreateAssetBaruPage,
)
from utils.catatan_alur import CatatanAlur
from utils.read_data import read_data

data = read_data("internal/e2e_001_data.json")
info = data["step_1_informasi"]
# Harga di External ditulis ringkas, diturunkan dari harga yang diinput
harga_juta = f"{int(data['step_2_harga']['price']) / 1_000_000:g}".replace(".", ",")
harga_external = f"Rp {harga_juta} Juta"

NAMA_LANGKAH = [
    "Menambahkan aset baru",
    "Menyetujui pengajuan aset",
    "Memastikan aset belum tampil di External",
    "Mempublikasikan aset",
    "Melihat aset di External",
    "Menghentikan tayang aset",
]


@pytest.fixture
def pengunjung(browser: Browser):
    """Browser terpisah tanpa login untuk melihat Portal External."""
    context = browser.new_context(viewport={"width": 1920, "height": 1080})
    yield context.new_page()
    context.close()


@pytest.fixture
def catatan():
    """Ringkasan PASSED / FAILED / BELUM DITES ditulis walau tes gagal."""
    catatan = CatatanAlur("E2E-001", NAMA_LANGKAH)
    yield catatan
    catatan.simpan()


@pytest.fixture
def aset_dibuat(logged_in_internal: Page, pengunjung: Page):
    """Catat aset yang dibuat; pastikan tidak tertinggal tayang walau tes gagal."""
    list_page = AssetBaruListPage(logged_in_internal)
    permintaan = list_page.pantau_publish()
    aset = {}
    yield aset
    # Jaring pengaman: setelah sempat publish, status akhir dicek di Internal dan External
    if aset.get("pernah_publish"):
        # Tunggu server menjawab dulu; pindah halaman terlalu cepat membaca status lama
        jawaban = [p.response() for p in permintaan]
        kode = aset["kode"]
        list_page.open()
        list_page.search_aset(kode)
        expect(list_page.row_aset(kode)).to_have_attribute("data-row-key", aset["id"])
        list_page.hentikan_tayang_bila_aktif(kode)
        # Muat ulang agar yang diperiksa status tersimpan di server
        list_page.open()
        list_page.search_aset(kode)
        expect(list_page.publish_switch(kode)).to_have_attribute(
            "aria-checked", "false"
        )
        katalog = AsetBaruExternalPage(pengunjung)
        hilang = katalog.cari_sampai(info["project"], kode, tampil=False)
        assert hilang, f"{kode} masih tampil di katalog External"
        assert None not in jawaban, f"Hasil publish tidak pasti, cek manual {kode}"


class TestE2EAsetBaruTayang:
    @allure.title("[E2E-001] Menambahkan aset baru sampai tayang")
    @pytest.mark.smoke
    def test_e2e_001_aset_baru_tayang(
        self,
        logged_in_internal: Page,
        pengunjung: Page,
        aset_dibuat: dict,
        catatan: CatatanAlur,
    ):
        # 1. Arrange
        page = logged_in_internal
        page.set_viewport_size({"width": 1920, "height": 1080})
        list_page = AssetBaruListPage(page)
        form = CreateAssetBaruPage(page)
        approval = ApprovalAsetBaruPage(page)
        katalog = AsetBaruExternalPage(pengunjung)
        judul_unit = f"{info['cluster']} - {info['unit_type']}"

        # 2. Act & Assert per langkah alur
        with catatan.langkah(1, page):
            list_page.open()
            list_page.click_input_aset_baru()
            form.fill_step_1_informasi(info)
            expect(form.harga_input).to_be_visible()
            form.fill_step_2_harga(data["step_2_harga"])
            expect(form.foto_file_input).to_be_attached()
            form.upload_step_3_galeri(data["step_3_galeri"])
            form.fill_step_4_legalitas(data["step_4_legalitas"])
            form.fill_step_5_lokasi(data["step_5_lokasi"])
            # Response 201 membuktikan aset ini baru dibuat, bukan detail aset lama
            with page.expect_response(
                lambda r: r.request.method == "POST"
                and r.url.endswith("/assets/primary/all"),
                timeout=90000,
            ) as pengajuan:
                form.fill_step_6_fasilitas(data["step_6_fasilitas"])
            assert pengajuan.value.status == 201
            id_baru = pengajuan.value.json()["data"]["id"]
            aset_dibuat["id"] = id_baru
            page.wait_for_url(f"**/aset-baru/detail/{id_baru}", timeout=90000)
            breadcrumb = page.get_by_text(re.compile(r"^Detail Aset [A-Z]+-\d+$"))
            expect(breadcrumb).to_be_visible()
            kode = breadcrumb.inner_text().split()[-1]
            aset_dibuat["kode"] = catatan.kode_aset = kode
            allure.dynamic.parameter("Kode Aset", kode)
            expect(page.get_by_text("Unpublished")).to_be_visible()
            approval.open()
            approval.filter_kode(kode)
            # Kode yang terbaca harus milik ID dari server sebelum aset diproses
            expect(approval.row_aset(kode)).to_have_attribute("data-row-key", id_baru)
            expect(approval.row_aset(kode)).to_contain_text("Menunggu Verifikasi")

        with catatan.langkah(2, page):
            approval.setujui(kode)
            expect(page.get_by_text("Aset berhasil disetujui")).to_be_visible()
            expect(approval.row_aset(kode)).to_contain_text("Terverifikasi")

        with catatan.langkah(3, pengunjung):
            assert kode not in katalog.daftar_kode(info["project"])
            expect(katalog.card_aset(kode)).to_have_count(0)

        with catatan.langkah(4, page):
            list_page.open()
            list_page.search_aset(kode)
            expect(list_page.row_aset(kode)).to_have_attribute("data-row-key", id_baru)
            expect(list_page.publish_switch(kode)).to_have_attribute(
                "aria-checked", "false"
            )
            aset_dibuat["pernah_publish"] = True
            with page.expect_response(
                f"**/assets/primary/all/{id_baru}/publish"
            ) as publikasi:
                list_page.toggle_publish(kode)
            assert publikasi.value.ok
            expect(page.get_by_text("Aset berhasil dipublikasikan")).to_be_visible()
            expect(list_page.row_aset(kode)).to_contain_text("Aktif (Published)")

        with catatan.langkah(5, pengunjung):
            muncul = katalog.cari_sampai(info["project"], kode, tampil=True)
            assert muncul, f"{kode} belum muncul di katalog External"
            expect(katalog.card_aset(kode)).to_be_visible()
            katalog.buka_detail(kode, judul_unit)
            expect(katalog.judul_detail).to_have_text(
                f"{info['project']} - {judul_unit}"
            )
            for label, nilai in (
                ("Kode Aset", kode),
                ("Pengembang Mitra", info["developer"]),
                ("Nama Properti", info["project"]),
                ("Klaster", info["cluster"]),
                ("Tipe Unit", info["unit_type"]),
            ):
                expect(katalog.field_detail(label)).to_have_text(nilai)
            expect(katalog.harga_detail).to_have_text(harga_external)
            link_detail = pengunjung.url

        with catatan.langkah(6, page, pengunjung):
            list_page.open()
            list_page.search_aset(kode)
            expect(list_page.row_aset(kode)).to_have_attribute("data-row-key", id_baru)
            list_page.toggle_publish(kode)
            expect(
                page.get_by_text("Aset berhasil diturunkan dari katalog")
            ).to_be_visible()
            expect(list_page.publish_switch(kode)).to_have_attribute(
                "aria-checked", "false"
            )
            hilang = katalog.cari_sampai(info["project"], kode, tampil=False)
            assert hilang, f"{kode} masih tampil di katalog External"
            expect(katalog.card_aset(kode)).to_have_count(0)
            pengunjung.goto(link_detail)
            expect(katalog.tidak_ditemukan_text).to_be_visible(timeout=30000)
