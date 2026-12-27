
from uuid import uuid4

from supabase import create_client

from app.config import settings


def get_test_client():
    url = settings.SUPABASE_URL
    secret_key = settings.SUPABASE_SECRET_KEY.get_secret_value()

    assert url, "SUPABASE_URL is missing."
    assert secret_key, "SUPABASE_SECRET_KEY is missing."

    return create_client(url, secret_key)


def test_storage_bucket():
    client = get_test_client()

    bucket = client.storage.get_bucket(
        settings.SUPABASE_BUCKET
    )

    assert bucket.id == settings.SUPABASE_BUCKET
    assert bucket.public is False

    print("\nStorage bucket connection successful.")
    print("Bucket name:", bucket.id)
    print("Public access:", bucket.public)


def test_storage_file_lifecycle():
    client = get_test_client()

    bucket = client.storage.from_(
        settings.SUPABASE_BUCKET
    )

    file_path = f"integration-tests/{uuid4()}/sample.txt"

    content = b"Agentic RAG Supabase Storage Test"

    uploaded = False

    try:
        # Upload file
        bucket.upload(
            path=file_path,
            file=content,
            file_options={
                "content-type": "text/plain"
            },
        )

        uploaded = True
        print("\nFile uploaded successfully.")

        # Download file
        downloaded_content = bucket.download(file_path)

        assert downloaded_content == content

        print("File downloaded successfully.")
        print("File content verified successfully.")

    finally:
        # Delete temporary test file
        if uploaded:
            bucket.remove([file_path])
            print("Test file deleted successfully.")
