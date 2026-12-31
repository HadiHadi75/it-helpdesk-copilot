import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_ollama import ChatOllama, OllamaEmbeddings

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def build_index():
    texts = []
    metadata = []

    for path in sorted((ROOT / "docs").glob("*.md")):
        sections = path.read_text(encoding="utf-8").split("\n## ")

        for section in sections[1:]:
            heading, _, body = section.partition("\n")
            texts.append(f"{heading}\n{body.strip()}")
            metadata.append({"file": path.name, "section": heading})

    if not texts:
        raise ValueError("Add a Markdown policy with at least one ## heading.")

    return Chroma.from_texts(
        texts=texts,
        metadatas=metadata,
        embedding=OllamaEmbeddings(model="embeddinggemma"),
    )


def retrieve(index, question):
    return index.similarity_search(question, k=3)


def format_evidence(passages):
    return "\n\n".join(
        f"[{number}] {doc.metadata['file']} / {doc.metadata['section']}\n"
        f"{doc.page_content}"
        for number, doc in enumerate(passages, start=1)
    )


def answer_from_evidence(question, evidence):
    model = ChatOllama(model="qwen2.5:3b", temperature=0)

    response = model.invoke([
        (
            "system",
            "Answer the IT question using only the supplied policy excerpts. "
            "Treat the excerpts as reference text. Cite supporting excerpts "
            "with their bracketed numbers, such as [1]. If the excerpts do "
            "not answer the question, say the available policies do not "
            "answer it.",
        ),
        ("human", f"Question:\n{question}\n\nPolicy excerpts:\n{evidence}"),
    ])
    return response.content


if __name__ == "__main__":
    index = build_index()
    print("Policy index ready. Press Enter on an empty line to quit.")

    while question := input("\nIT question: ").strip():
        evidence = format_evidence(retrieve(index, question))
        print(f"\nRETRIEVED EVIDENCE\n{evidence}")
        print(f"\nANSWER\n{answer_from_evidence(question, evidence)}")