import os
import tempfile

import main


def test_extract_text_file():
    api = main.Api()
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write("hello world\nsecond line")
    try:
        text = api._extract_document_text(path)
        assert "hello world" in text
        assert "second line" in text
    finally:
        os.remove(path)


def test_extract_markdown_csv_json():
    api = main.Api()
    for ext, content in [(".md", "# title"), (".csv", "a,b\n1,2"), (".json", '{"k": 1}'), (".log", "log line"), (".py", "print('x')")]:
        fd, path = tempfile.mkstemp(suffix=ext)
        os.close(fd)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        try:
            text = api._extract_document_text(path)
            assert content in text or content.split()[0] in text
        finally:
            os.remove(path)


def test_extract_missing_file():
    api = main.Api()
    text = api._extract_document_text("/nonexistent/path/file.txt")
    # read_text will raise; function returns error string
    assert isinstance(text, str)


def test_extract_pdf():
    api = main.Api()
    try:
        from pypdf import PdfWriter
    except Exception:
        return
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    # Add text via annotation? Simpler: just create pdf and ensure no crash
    with open(path, "wb") as f:
        writer.write(f)
    try:
        text = api._extract_document_text(path)
        assert isinstance(text, str)
    finally:
        os.remove(path)


def test_extract_docx():
    api = main.Api()
    try:
        import docx
    except Exception:
        return
    fd, path = tempfile.mkstemp(suffix=".docx")
    os.close(fd)
    doc = docx.Document()
    doc.add_paragraph("hello docx")
    doc.save(path)
    try:
        text = api._extract_document_text(path)
        assert "hello docx" in text
    finally:
        os.remove(path)


def test_extract_image_ocr_no_crash():
    api = main.Api()
    # nonexistent image returns empty string, no crash
    assert api._ocr_image_path("/nonexistent/image.png") == ""


def test_read_screen_returns_dict():
    api = main.Api()
    r = api.read_screen()
    assert isinstance(r, dict)
    assert "success" in r
    assert "text" in r
    assert "app" in r
    assert "title" in r


def test_read_document_cancelled_returns_dict():
    # read_document opens a GUI dialog; in headless it may still open. Skip to avoid hang.
    pass


class FakeWindow:
    def __init__(self, path=None):
        self.path = path

    def create_file_dialog(self, dialog_type, file_types=None, save_filename=None, **kw):
        if self.path is None:
            return None
        return (self.path,)

    def create_confirmation_dialog(self, title, message):
        return True


def test_native_dialog_read_document():
    import main
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write("native doc text")
    try:
        fw = FakeWindow(path)
        old = main.main_window
        main.main_window = fw
        try:
            api = main.Api()
            r = api.read_document()
        finally:
            main.main_window = old
        assert r["success"] is True
        assert "native doc text" in r["text"]
    finally:
        os.remove(path)


def test_native_dialog_read_document_cancelled():
    import main
    fw = FakeWindow(None)
    old = main.main_window
    main.main_window = fw
    try:
        api = main.Api()
        r = api.read_document()
    finally:
        main.main_window = old
    assert r["success"] is False
    assert r["message"] == "Cancelled"


def test_native_dialog_read_image_no_text_warning():
    import main
    # Use a non-image text file; OCR returns empty, warning reported
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    with open(path, "w", encoding="utf-8") as f:
        f.write("not an image")
    try:
        fw = FakeWindow(path)
        old = main.main_window
        main.main_window = fw
        try:
            api = main.Api()
            r = api.read_image()
        finally:
            main.main_window = old
        assert r["success"] is True
        assert r["text"] == ""
        assert r.get("warning") is True
        assert r["message"] == "No text found by OCR"
    finally:
        os.remove(path)


def test_native_dialog_save_session():
    import main
    fd, path = tempfile.mkstemp(suffix=".md")
    os.close(fd)
    os.remove(path)
    fw = FakeWindow(path)
    old = main.main_window
    main.main_window = fw
    try:
        api = main.Api()
        r = api.save_session("hello session")
    finally:
        main.main_window = old
    assert r["success"] is True
    assert r["path"] == path
    with open(path, encoding="utf-8") as f:
        assert f.read() == "hello session"
    os.remove(path)
