from memory_store import MemoryStore


def main() -> None:
    store = MemoryStore("./memory.db")
    store.add(id="m1", agent="winnie", kind="note", text="JiraFlow outreach: batch2 prospects ready.")
    store.add(id="m2", agent="winnie", kind="decision", text="Do not send to unverified emails; prefer LinkedIn.")

    print("LIST:")
    for r in store.list(limit=10):
        print(r.id, r.kind, r.text)

    print("\nSEARCH 'LinkedIn':")
    for r in store.search_fts("LinkedIn"):
        print(r.id, r.text)


if __name__ == "__main__":
    main()
