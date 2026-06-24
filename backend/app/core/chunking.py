import re

DEFAULT_SEPARATORS = [
    "\n\n",      
    "\n",        
    ". ",        
    "؟ ",        
    "! ",        
    "? ",        
    "، ",        
    "؛ ",        
    "; ",        
    ", ",        
    " ",         
    "",         
]
def normalize(text:str)->str:
    text = text.replace("\r\n","\n").replace("\r","\n")
    text = re.sub(fr"\n{3,}","\n\n",text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()

def _split_by_separator(text:str , separator : str)->list[str]:
    if separator =="":
        return list(text)
    if separator not in text:
        return [text]
    parts = text.split(separator)
    return [p + separator for p in parts[:-1]] + [parts[-1]]

def _recursive_split(text: str, chunk_size: int, separators: list[str]) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    for i, sep in enumerate(separators):
        pieces = _split_by_separator(text, sep)
        if len(pieces) == 1:
            continue
        result = []
        remaining_seps = separators[i + 1:]
        for piece in pieces:
            if len(piece) <= chunk_size:
                result.append(piece)
            else:
                result.extend(_recursive_split(piece, chunk_size, remaining_seps))
        return result



def _smart_join(left: str, right: str) -> str:
    if not left:
        return right
    if not right:
        return left
    punct = ".!?;:,؟،؛"
    if left[-1] in punct and right[0].isalnum():
        return left + " " + right
    if left[-1].isalnum() and right[0].isalnum():
        return left + " " + right
    return left + right

def _merge_small_pieces(pieces: list[str], chunk_size: int, overlap: int) -> list[str]:
    chunks: list[str] = []
    current = ""

    for piece in pieces:
        candidate = _smart_join(current, piece)

        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current.strip():
                chunks.append(current.strip())

            tail = current[-overlap:] if overlap and current else ""

            if " " in tail:
                tail = tail[tail.find(" ") + 1 :]

            current = _smart_join(tail.strip(), piece).strip()

    if current.strip():
        chunks.append(current.strip())

    return chunks

def chunk_text(text:str,chunk_size = 1000 , overlap = 150 , min_chunk_size = 50)->list[str]:
    text = normalize(text)
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]
    pieces = _recursive_split(text,chunk_size,DEFAULT_SEPARATORS)
    chunks = _merge_small_pieces(pieces,chunk_size,overlap)
    return [c for c in chunks if len(c) >= min_chunk_size]