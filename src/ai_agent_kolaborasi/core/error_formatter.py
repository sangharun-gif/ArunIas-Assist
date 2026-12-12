"""Error formatting utilities - parse HTTP errors into user-friendly messages."""


def _fmt_err(e: Exception) -> str:
    """Parse HTTP error and return user-friendly Indonesian message."""
    msg = str(e)
    for code in ("400", "401", "402", "403", "404", "429", "500", "502", "503"):
        if code in msg:
            tips = {
                "400": " → Bad request (format salah / parameter kurang)",
                "401": " → API key tidak valid / expired",
                "402": " → Saldo/kredit habis, top-up dulu",
                "403": " → Akses ditolak (key valid tapi tidak punya akses model ini)",
                "404": " → Endpoint/model tidak ditemukan",
                "429": " → Rate limit, tunggu sebentar lalu coba lagi",
                "500": " → Server error, coba lagi nanti",
                "502": " → Bad gateway, server sedang gangguan",
                "503": " → Service unavailable, coba lagi nanti",
            }
            return f"HTTP {code}{tips.get(code, '')}"
    return msg
