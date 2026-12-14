"""Kullanıcının sorusunu seçili bölüm metniyle birlikte bir yapay zekâ modeline gönderir.

Anahtar ve model ortam değişkenlerinden okunur:
  ANTHROPIC_API_KEY   (zorunlu)
  TEFSIR_AI_MODEL     (isteğe bağlı, varsayılan: claude-sonnet-5-5)
"""
import os


def ask(question: str, context: str) -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return ("Yapay zekâ yorumu için ANTHROPIC_API_KEY ortam değişkeni tanımlı değil. "
                "Anahtarı kod veya sohbet içine yazmayın; ortam değişkeni olarak verin.")
    try:
        import anthropic
    except ImportError:
        return "Yapay zekâ kütüphanesi kurulu değil: pip install anthropic"
    client = anthropic.Anthropic(api_key=key)
    model = os.environ.get("TEFSIR_AI_MODEL", "claude-sonnet-5-5")
    prompt = (
        "Aşağıda bir tefsir bölümü var. Kullanıcının sorusunu bu metne dayanarak, "
        "tarafsız ve kaynağa sadık biçimde Türkçe yanıtla. Metinde olmayan bir şey "
        "uydurma, emin olmadığını söyle.\n\n"
        f"<tefsir>\n{context}\n</tefsir>\n\n<soru>\n{question}\n</soru>"
    )
    msg = client.messages.create(model=model, max_tokens=1200,
                                 messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
