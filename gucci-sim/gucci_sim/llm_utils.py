from openai.types.chat import ChatCompletionMessage


def extract_response_text(msg: ChatCompletionMessage) -> str:
    content = msg.content or ""
    if not content:
        content = getattr(msg, "reasoning_content", None) or ""
    return content


def strip_thinking_tags(content: str) -> str:
    if "think" not in content:
        return content
    for end_tag in ("</thinking>", "</think>"):
        pos = content.find(end_tag)
        if pos != -1:
            return content[pos + len(end_tag):].strip()
    return content.replace("<think>", "").strip()
