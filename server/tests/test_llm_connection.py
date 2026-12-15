from app.config import settings
from app.services.llm import get_llm_service


def test_llm_connection():

    print("=" * 60)
    print("GEMINI API CONNECTION TEST")
    print("=" * 60)

    print("Model:", settings.LLM_MODEL)
    print("Temperature:", settings.TEMPERATURE)
    print("API Key Loaded:", bool(settings.GOOGLE_API_KEY))

    llm_service = get_llm_service()

    response = llm_service.test_connection()

    assert response.strip(), "Empty Gemini response."

    print("\nGemini Response:")
    print(response)

    print("\nAPI connection successful!")


if __name__ == "__main__":
    test_llm_connection()