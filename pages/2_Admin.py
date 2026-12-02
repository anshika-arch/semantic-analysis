"""Password-protected document management page."""

from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import streamlit as st
from docx import Document as WordDocument
from docx.opc.exceptions import PackageNotFoundError
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from streamlit.errors import StreamlitSecretNotFoundError

from src.db import (
    add_document,
    delete_document,
    get_document,
    get_documents,
    initialize_database,
    update_document,
)


ROOT_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT_DIR / "data" / "semantic_search.db"
SAMPLE_DOCUMENTS_PATH = ROOT_DIR / "data" / "sample_docs.csv"

st.set_page_config(page_title="Document admin", page_icon="🗂️", layout="wide")
initialize_database(DATABASE_PATH, SAMPLE_DOCUMENTS_PATH)

st.title("Document administration")
try:
    expected_password = st.secrets["admin_password"]
except (KeyError, StreamlitSecretNotFoundError):
    st.error(
        "Admin access is not configured. Add `admin_password` to "
        "`.streamlit/secrets.toml` locally or the app's Streamlit Cloud secrets."
    )
    st.stop()

entered_password = st.text_input("Admin password", type="password")
if entered_password != expected_password:
    st.info("Enter the configured admin password to manage documents.")
    st.stop()

st.success("Admin access granted.")


def extract_uploaded_text(uploaded_file) -> str:
    """Extract plain text from a supported upload."""
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix == ".txt":
        return uploaded_file.getvalue().decode("utf-8-sig")
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(uploaded_file.getvalue()))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if suffix == ".docx":
        document = WordDocument(BytesIO(uploaded_file.getvalue()))
        return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
    raise ValueError("Unsupported file type. Upload a .txt, .pdf, or .docx file.")


add_tab, edit_tab, upload_tab = st.tabs(["Add a document", "Edit or delete", "Upload files"])

with add_tab:
    with st.form("add_document_form", clear_on_submit=True):
        title = st.text_input("Title")
        category = st.text_input("Category", value="General")
        content = st.text_area("Document text", height=220)
        submitted = st.form_submit_button("Add document")
    if submitted:
        if not title.strip() or not content.strip():
            st.error("Both a title and document text are required.")
        else:
            add_document(DATABASE_PATH, title.strip(), content.strip(), category.strip() or "General")
            st.success("Document added.")
            st.rerun()

with edit_tab:
    documents = get_documents(DATABASE_PATH)
    if not documents:
        st.info("No documents are available.")
    else:
        label_by_id = {
            int(document["document_id"]): f"{document['title']} ({document['category']})"
            for document in documents
        }
        selected_id = st.selectbox(
            "Choose a document",
            options=list(label_by_id),
            format_func=lambda document_id: label_by_id[document_id],
        )
        selected = get_document(DATABASE_PATH, selected_id)
        if selected is not None:
            with st.form("edit_document_form"):
                edited_title = st.text_input("Title", value=selected["title"])
                edited_category = st.text_input("Category", value=selected["category"])
                edited_content = st.text_area(
                    "Document text",
                    value=selected["content"],
                    height=220,
                )
                save_changes = st.form_submit_button("Save changes")
            if save_changes:
                if not edited_title.strip() or not edited_content.strip():
                    st.error("Both a title and document text are required.")
                else:
                    update_document(
                        DATABASE_PATH,
                        selected_id,
                        edited_title.strip(),
                        edited_content.strip(),
                        edited_category.strip() or "General",
                    )
                    st.success("Document updated.")
                    st.rerun()

            if st.button("Delete selected document", type="secondary"):
                delete_document(DATABASE_PATH, selected_id)
                st.success("Document deleted.")
                st.rerun()

with upload_tab:
    uploaded_files = st.file_uploader(
        "Select .txt, .pdf, or .docx files",
        type=["txt", "pdf", "docx"],
        accept_multiple_files=True,
    )
    upload_category = st.text_input("Category for uploaded files", value="Uploaded")
    if st.button("Import uploaded files", disabled=not uploaded_files):
        imported = 0
        for uploaded_file in uploaded_files:
            try:
                extracted_text = extract_uploaded_text(uploaded_file).strip()
            except (
                UnicodeDecodeError,
                ValueError,
                PdfReadError,
                PackageNotFoundError,
                BadZipFile,
                OSError,
            ) as exc:
                st.error(f"Could not read {uploaded_file.name}: {exc}")
                continue
            if not extracted_text:
                st.warning(f"{uploaded_file.name} contains no extractable text.")
                continue
            add_document(
                DATABASE_PATH,
                Path(uploaded_file.name).stem,
                extracted_text,
                upload_category.strip() or "Uploaded",
            )
            imported += 1
        if imported:
            st.success(f"Imported {imported} document(s).")
            st.rerun()
