"""New HTTP API layer for the React frontend.

Everything in this package is additive -- it wraps pipeline.py and
reuses pure (non-Streamlit) functions from ui/ (ui/blog_viewer.py's
to_article_html(), ui/docx_export.py's markdown_to_docx_bytes(),
ui/saved_posts.py's helpers). Nothing in backend/, pipeline.py, or any
ui/ module is modified by this package.

Run from the project root, same as bwa_frontend.py:

    uvicorn api.main:app --reload --port 8000
"""
