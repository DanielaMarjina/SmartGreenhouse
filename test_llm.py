from llm import get_llm_client, get_llm_model, get_llm_provider


def main():
    provider = get_llm_provider()
    model = get_llm_model()
    client = get_llm_client()

    print(f"Provider: {provider}")
    print(f"Model: {model}")
    print("Sending test request...")

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly: SmartGreenhouse connection successful."
            }
        ]
    )

    print("\nModel response:")
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
