from langchain_ollama import ChatOllama


def main() -> None:
    model = ChatOllama(
        model="qwen2.5:1.5b",
        temperature=0,
    )

    response = model.invoke(
        "In one short sentence, explain what low stock means for a shop."
    )

    print(response.content)


if __name__ == "__main__":
    main()
