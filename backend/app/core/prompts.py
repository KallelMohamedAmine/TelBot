



def build_rag_prompt(question :str, context_chunks : list[str]) -> str :
    if not context_chunks :
        return f"""You are a helpful assistant.
    you have no document context available.
    Question : {question}
    Answer:"""
    
    context_block = ""
    for i ,chunk in enumerate(context_chunks , start = 1 ):
        context_block += f'\n -- chunk{i}---\n{chunk}\n'
    
    prompt = f"""You are a helpful assistant for Telnet employees.
Answer the question using ONLY the context below.

Rules:
- If the answer is directly stated, answer it concisely.
- If the context has a date range and the user asks for a deadline or end date, use the END of that range.
- If the context is a table with messy formatting, still read the row values normally.
- If the answer is truly not in the context, say: "I don't know based on the provided documents."
- Do not invent information.

Context:
{context_block}

Question: {question}
Answer:"""
    return prompt
        