from uuid import uuid4
from app.services.supabase_storage import (
    SupabaseStorageService,
)
from app.services.storage_base import (
    build_storage_path,
)


def make_test_pdf():

    stream = (
        b"BT /F1 12 Tf 20 100 Td "
        b"(Agentic RAG storage test) Tj ET"
    )

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",

        b"<< /Type /Pages /Kids [3 0 R] "
        b"/Count 1 >>",

        b"<< /Type /Page /Parent 2 0 R "
        b"/MediaBox [0 0 200 200] "
        b"/Resources << /Font << /F1 4 0 R >> >> "
        b"/Contents 5 0 R >>",

        b"<< /Type /Font /Subtype /Type1 "
        b"/BaseFont /Helvetica >>",

        (
            b"<< /Length "
            + str(len(stream)).encode()
            + b" >>\nstream\n"
            + stream
            + b"\nendstream"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")

    offsets = [0]

    for index, obj in enumerate(objects, 1):

        offsets.append(len(pdf))

        pdf.extend(
            f"{index} 0 obj\n".encode()
        )

        pdf.extend(obj)

        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)

    pdf.extend(
        f"xref\n0 {len(offsets)}\n".encode()
    )

    pdf.extend(b"0000000000 65535 f \n")

    for offset in offsets[1:]:

        pdf.extend(
            f"{offset:010d} 00000 n \n".encode()
        )

    pdf.extend(
        (
            f"trailer\n"
            f"<< /Size {len(offsets)} "
            f"/Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n"
            f"%%EOF\n"
        ).encode()
    )

    return bytes(pdf)


def test_cloud_pdf_storage():

    storage = SupabaseStorageService()

    object_path = build_storage_path(
        str(uuid4()),
        "storage-test.pdf",
        prefix="integration-tests",
    )

    content = make_test_pdf()

    try:

        storage.upload_file(
            object_path,
            content,
            "application/pdf",
        )

        downloaded = storage.download_file(
            object_path
        )

        assert downloaded == content

        assert downloaded.startswith(
            b"%PDF-"
        )

    finally:

        storage.delete_file(object_path)
