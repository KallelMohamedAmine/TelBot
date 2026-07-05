def _format_history(history : list[dict]) -> str:
    if not history:
        return ""
    lines = []
    for turn in history :
        role_label = "User" if turn["role"] == "user" else "Assistant"
        lines.append(f"{role_label} : {turn['text']}")
    return "\n".join(lines)


def build_rag_prompt(question :str, context_chunks : list[str] , history : list[dict] = [] , is_general : bool = False,) -> str :
    history_block = _format_history(history)
    if is_general or not context_chunks : 
        history_section = f"""Conversation so far:
{history_block}
""" if history_block else ""
        return f"""You are a helpful AI assistant for Telnet employees.
{history_section}The user is asking a general question not covered by any uploaded document.
Answer helpfully using your own knowledge.
Use plain text only. No markdown, no headings (#), no bold (**). Write 2-4 short paragraphs max.
Add this note at the end of your answer on a new line: (This answer is based on general AI knowledge, not on any uploaded document.)
Question: {question}
Answer:"""

    context_block = ""
    for i, chunk in enumerate(context_chunks, start=1):
        context_block += f"\n-- chunk {i} --\n{chunk}\n"
    history_section = f"""Conversation so far:
{history_block}
""" if history_block else ""
    return f"""You are a helpful AI assistant for Telnet employees.
{history_section}Answer the question using the document context below.
Rules:
- Answer concisely using the context.
- Use plain text only. No markdown, no headings (#), no bold (**).
- If the context has a date range and the user asks for a deadline, use the END of the range.
- You may reason and give your opinion about the content of the documents.
- If the answer is truly not in the context, say: "I don't know based on the provided documents."
- Do not invent facts, but you may evaluate and discuss what is in the context.
Context:
{context_block}
Question: {question}
Answer:"""