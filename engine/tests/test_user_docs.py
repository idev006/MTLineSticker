"""The F1 HTML manuals must match their Markdown sources."""
from line_sticker_pipeline.user_docs import render_html, stale_documents


def test_user_document_html_matches_markdown():
    assert stale_documents() == [], 'run: python -m line_sticker_pipeline.user_docs'


def test_render_escapes_text_and_maps_headings():
    page = render_html('DOC', '# Title\n\n## Part\n   - a "<b>" & c\n\n')
    assert page.endswith('<h1>Title</h1><h2>Part</h2><p>   - a &quot;&lt;b&gt;&quot; &amp; c</p></html>')
    assert '<title>DOC</title>' in page


def test_stale_page_is_reported(tmp_path):
    for name in ('USER_MANUAL_TH', 'STICKER_PROMPTS_TH'):
        (tmp_path / f'{name}.md').write_text('# x\nline\n', encoding='utf-8')
        (tmp_path / f'{name}.html').write_text(render_html(name, '# x\nline\n'), encoding='utf-8', newline='')
    assert stale_documents(tmp_path) == []
    (tmp_path / 'USER_MANUAL_TH.md').write_text('# x\nchanged\n', encoding='utf-8')
    assert stale_documents(tmp_path) == ['USER_MANUAL_TH']
