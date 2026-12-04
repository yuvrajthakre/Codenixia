"""Document ingestion and retrieval for the course knowledge assistant."""

from __future__ import annotations

import csv
import hashlib
import io
import logging
import re
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path, PurePath
from typing import Any

from src.config import settings
from src.course_catalog import course_documents, find_course_name, find_course_names
from src.database import (
    delete_knowledge_document_record,
    list_knowledge_documents,
    log_activity,
    save_knowledge_document,
)

logger = logging.getLogger(__name__)
COLLECTION_NAME = "course_knowledge"
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv", ".xlsx", ".pptx", ".html", ".htm", ".png", ".jpg", ".jpeg"}
BUILTIN_SOURCE_ID = "builtin:codenixia-course-catalog"


class KnowledgeIndexingError(RuntimeError):
    """Raised when a source cannot be extracted or indexed."""


def _data_directory() -> Path:
    configured = Path(settings.knowledge_data_dir).expanduser()
    if not configured.is_absolute():
        configured = Path(__file__).resolve().parent.parent / configured
    return configured.resolve()


def document_directory() -> Path:
    return _data_directory() / "course_documents"


def chroma_directory() -> Path:
    return _data_directory() / "chroma"


def _embedding_profile() -> str:
    if settings.embedding_provider == "gemini":
        model = settings.gemini_embedding_model
    elif settings.embedding_provider == "openai":
        model = settings.openai_embedding_model
    else:
        raise KnowledgeIndexingError(
            "EMBEDDING_PROVIDER must be either 'gemini' or 'openai'."
        )
    return f"{settings.embedding_provider}:{model}"


def _collection_name() -> str:
    profile_hash = hashlib.sha256(_embedding_profile().encode("utf-8")).hexdigest()[:12]
    return f"{COLLECTION_NAME}_{profile_hash}"


def _document(text: str, metadata: dict[str, Any]):
    from langchain_core.documents import Document

    return Document(page_content=text, metadata=metadata)


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())


def _expanded_search_query(query: str) -> str:
    normalized = query.casefold()
    additions = []
    if any(term in normalized for term in ("fee", "price", "cost", "फीस", "शुल्क", "paisa")):
        additions.extend(("fees", "price", "cost"))
    if any(term in normalized for term in ("duration", "samay", "समय", "अवधि", "mahine", "महीने")):
        additions.extend(("duration", "months", "time"))
    if any(
        term in normalized
        for term in ("syllabus", "module", "topic", "पाठ्यक्रम", "मॉड्यूल", "क्या सीख", "kya seekh")
    ):
        additions.extend(("syllabus", "module", "topics"))
    if any(
        term in normalized
        for term in ("placement", "job assistance", "naukri", "नौकरी", "internship", "इंटर्नशिप")
    ):
        additions.extend(("placement assistance", "career", "internship"))
    return " ".join((query, *additions))


def _is_course_discovery_query(query: str) -> bool:
    return bool(
        re.search(
            r"\b(available courses|list (?:all )?courses|what courses|which courses|"
            r"recommend|suitable|beginner|compare)\b",
            query,
            flags=re.IGNORECASE,
        )
        or any(
            term in query.casefold()
            for term in ("कौन से कोर्स", "कोर्स बत", "कोर्स की सूची", "कौन-कौन से")
        )
    )


def _ocr_image(image, context: str) -> str:
    try:
        import pytesseract
    except ImportError as exc:
        raise KnowledgeIndexingError(
            "OCR requires pytesseract and the Tesseract executable."
        ) from exc
    try:
        return pytesseract.image_to_string(image).strip()
    except Exception as exc:
        raise KnowledgeIndexingError(f"OCR failed for {context}: {exc}") from exc


def _ocr_image_bytes(data: bytes, context: str) -> str:
    try:
        from PIL import Image
    except ImportError as exc:
        raise KnowledgeIndexingError("Image OCR requires Pillow.") from exc
    try:
        image = Image.open(io.BytesIO(data))
        return _ocr_image(image, context)
    except KnowledgeIndexingError:
        raise
    except Exception as exc:
        raise KnowledgeIndexingError(f"Could not read the image in {context}: {exc}") from exc


def _extract_pdf(data: bytes, source: str):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    documents = []
    scanned_pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        page_images = list(getattr(page, "images", []))
        image_text = []
        for image_file in page_images:
            image = getattr(image_file, "image", None)
            if image is not None:
                extracted = _ocr_image(image, f"{source}, page {page_number}")
                if extracted:
                    image_text.append(extracted)
        combined_text = "\n".join(part for part in (text, *image_text) if part)
        if combined_text:
            documents.append(
                _document(combined_text, {"page": page_number, "source": source})
            )
        elif not page_images:
            scanned_pages.append(page_number)
    if scanned_pages:
        try:
            from pdf2image import convert_from_bytes
            import pytesseract
        except ImportError as exc:
            raise KnowledgeIndexingError(
                "This PDF contains scanned pages. Install pdf2image and pytesseract, "
                "and make the Tesseract OCR executable available."
            ) from exc
        for page_number in scanned_pages:
            image = convert_from_bytes(
                data, first_page=page_number, last_page=page_number, dpi=160
            )[0]
            text = pytesseract.image_to_string(image).strip()
            if text:
                documents.append(_document(text, {"page": page_number, "source": source}))
    if not documents:
        raise KnowledgeIndexingError("No readable text was extracted from this PDF.")
    return documents


def _extract_document(name: str, data: bytes):
    suffix = Path(name).suffix.casefold()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise KnowledgeIndexingError(f"Unsupported document type: {suffix or '(no extension)'}")
    if suffix == ".pdf":
        return _extract_pdf(data, name)
    if suffix == ".docx":
        from docx import Document

        docx = Document(io.BytesIO(data))
        parts = [paragraph.text.strip() for paragraph in docx.paragraphs if paragraph.text.strip()]
        for table in docx.tables:
            parts.extend(
                " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                for row in table.rows
            )
        for relationship in docx.part.rels.values():
            if relationship.reltype.endswith("/image"):
                image_text = _ocr_image_bytes(
                    relationship.target_part.blob,
                    f"{name}, embedded image",
                )
                if image_text:
                    parts.append(image_text)
        text = "\n".join(part for part in parts if part)
    elif suffix == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        documents = []
        for sheet in workbook.worksheets:
            rows = [
                " | ".join(str(value).strip() for value in row if value is not None)
                for row in sheet.iter_rows(values_only=True)
            ]
            parts = [row for row in rows if row]
            for image in getattr(sheet, "_images", []):
                image_text = _ocr_image_bytes(
                    image._data(), f"{name}, sheet {sheet.title}"
                )
                if image_text:
                    parts.append(image_text)
            text = "\n".join(parts)
            if text:
                documents.append(
                    _document(text, {"source": name, "sheet": sheet.title})
                )
        workbook.close()
        if not documents:
            raise KnowledgeIndexingError("No readable text was extracted from this workbook.")
        return documents
    elif suffix == ".pptx":
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        presentation = Presentation(io.BytesIO(data))
        slides = []
        for slide_number, slide in enumerate(presentation.slides, start=1):
            parts = []
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text.strip():
                    parts.append(shape.text.strip())
                elif getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        row_text = " | ".join(
                            cell.text.strip() for cell in row.cells if cell.text.strip()
                        )
                        if row_text:
                            parts.append(row_text)
                elif getattr(shape, "shape_type", None) == MSO_SHAPE_TYPE.PICTURE:
                    image_text = _ocr_image_bytes(
                        shape.image.blob,
                        f"{name}, slide {slide_number}",
                    )
                    if image_text:
                        parts.append(image_text)
            if parts:
                slides.append(
                    _document(
                        "\n".join(parts),
                        {"source": name, "slide": slide_number},
                    )
                )
        if not slides:
            raise KnowledgeIndexingError("No readable text was extracted from this presentation.")
        return slides
    elif suffix in {".csv"}:
        decoded = data.decode("utf-8-sig")
        rows = csv.reader(io.StringIO(decoded))
        text = "\n".join(" | ".join(cell.strip() for cell in row) for row in rows)
    elif suffix in {".html", ".htm"}:
        parser = _TextExtractor()
        parser.feed(data.decode("utf-8", errors="replace"))
        text = "\n".join(parser.parts)
    elif suffix in {".png", ".jpg", ".jpeg"}:
        text = _ocr_image_bytes(data, name)
    else:
        text = data.decode("utf-8-sig", errors="replace")
    if not text.strip():
        raise KnowledgeIndexingError("No readable text was extracted from this document.")
    return [_document(text, {"source": name})]


def _split_documents(documents):
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150,
        add_start_index=True,
    )
    return splitter.split_documents(documents)


@lru_cache(maxsize=1)
def _get_embeddings():
    if settings.embedding_provider == "gemini":
        if not settings.gemini_api_key:
            return None
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        return GoogleGenerativeAIEmbeddings(
            model=settings.gemini_embedding_model,
            api_key=settings.gemini_api_key,
        )
    if settings.embedding_provider == "openai":
        if not settings.openai_api_key:
            return None
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            api_key=settings.openai_api_key,
        )
    raise KnowledgeIndexingError(
        "EMBEDDING_PROVIDER must be either 'gemini' or 'openai'."
    )


@lru_cache(maxsize=1)
def _get_vector_store():
    from langchain_chroma import Chroma

    chroma_directory().mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=_collection_name(),
        persist_directory=str(chroma_directory()),
        embedding_function=_get_embeddings(),
    )


def _hash_documents(documents) -> str:
    content = "\n".join(document.page_content for document in documents)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _index_source(name, source_id, documents, digest, file_path=""):
    chunks = _split_documents(documents)
    if not chunks:
        raise KnowledgeIndexingError(f"No text chunks were created for {name}.")
    for chunk in chunks:
        matched_courses = find_course_names(chunk.page_content)
        if not chunk.metadata.get("course") and len(matched_courses) == 1:
            chunk.metadata["course"] = matched_courses[0]
        if not chunk.metadata.get("category"):
            chunk.metadata["category"] = "Course document"
        if not chunk.metadata.get("module"):
            module_match = re.search(
                r"\b(?:module|unit|chapter)\s*(?:no\.?\s*)?\d+(?:\s*[:.-]\s*[^.\n]{1,80})?",
                chunk.page_content,
                re.IGNORECASE,
            )
            chunk.metadata["module"] = module_match.group(0) if module_match else "Unspecified"
        chunk.metadata.update(
            {"source_id": source_id, "source_name": name, "content_hash": digest}
        )
    embeddings = _get_embeddings()
    profile = _embedding_profile()
    if embeddings is None:
        save_knowledge_document(
            source_id, name, file_path, digest, len(chunks), "pending",
            f"Set credentials for {settings.embedding_provider} embeddings to index this source.",
            embedding_profile=profile,
        )
        return {"name": name, "status": "pending", "chunk_count": len(chunks)}

    save_knowledge_document(
        source_id,
        name,
        file_path,
        digest,
        0,
        "processing",
        embedding_profile=profile,
    )
    try:
        store = _get_vector_store()
        existing = store._collection.get(where={"source_id": source_id})
        old_ids = existing.get("ids", [])
        chunk_ids = [
            hashlib.sha256(f"{source_id}:{digest}:{index}".encode("utf-8")).hexdigest()
            for index in range(len(chunks))
        ]
        if old_ids:
            store.delete(ids=old_ids)
        if chunks:
            store.add_documents(chunks, ids=chunk_ids)
        save_knowledge_document(
            source_id,
            name,
            file_path,
            digest,
            len(chunks),
            "indexed",
            embedding_profile=profile,
        )
        return {"name": name, "status": "indexed", "chunk_count": len(chunks)}
    except Exception as exc:
        save_knowledge_document(
            source_id,
            name,
            file_path,
            digest,
            len(chunks),
            "error",
            str(exc),
            embedding_profile=profile,
        )
        log_activity("Knowledge indexing failed", f"{name}: {type(exc).__name__}: {exc}")
        raise KnowledgeIndexingError(f"Could not index {name}: {exc}") from exc


def ensure_builtin_catalog_indexed():
    documents = [
        _document(item["text"], item["metadata"]) for item in course_documents()
    ]
    digest = _hash_documents(documents)
    current = next(
        (
            row
            for row in list_knowledge_documents()
            if row["source_id"] == BUILTIN_SOURCE_ID
        ),
        None,
    )
    profile = _embedding_profile()
    if (
        current
        and current["content_hash"] == digest
        and current["embedding_profile"] == profile
        and current["status"] == "indexed"
    ):
        return current
    if (
        current
        and current["content_hash"] == digest
        and current["embedding_profile"] == profile
        and current["status"] == "pending"
        and _get_embeddings() is None
    ):
        return current
    return _index_source(
        "Provided Codenixia course catalog",
        BUILTIN_SOURCE_ID,
        documents,
        digest,
    )


def _safe_filename(name: str) -> str:
    filename = PurePath(str(name).replace("\\", "/")).name
    if not filename or filename in {".", ".."}:
        raise KnowledgeIndexingError("Please provide a valid document filename.")
    return filename


def ingest_uploaded_document(name: str, data: bytes, force: bool = False):
    filename = _safe_filename(name)
    suffix = Path(filename).suffix.casefold()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise KnowledgeIndexingError(
            f"Unsupported file type {suffix or '(no extension)'}. "
            f"Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}."
        )
    if not data:
        raise KnowledgeIndexingError(f"{filename} is empty.")
    directory = document_directory()
    directory.mkdir(parents=True, exist_ok=True)
    file_path = (directory / filename).resolve()
    if file_path.parent != directory.resolve():
        raise KnowledgeIndexingError("The document filename is not safe.")
    source_id = "upload:" + filename.casefold()
    digest = hashlib.sha256(data).hexdigest()
    current = next(
        (row for row in list_knowledge_documents() if row["source_id"] == source_id),
        None,
    )
    profile = _embedding_profile()
    if (
        not force
        and current
        and current["content_hash"] == digest
        and current["embedding_profile"] == profile
    ):
        if current["status"] == "indexed":
            return {"name": filename, "status": "unchanged", "chunk_count": current["chunk_count"]}
        if current["status"] == "pending":
            return {"name": filename, "status": "unchanged", "chunk_count": current["chunk_count"]}
    duplicate = next(
        (
            row
            for row in list_knowledge_documents()
            if row["source_id"] != source_id
            and row["content_hash"] == digest
            and row["embedding_profile"] == profile
            and row["status"] in {"indexed", "pending"}
        ),
        None,
    )
    if duplicate:
        return {
            "name": filename,
            "status": f"duplicate of {duplicate['name']}",
            "chunk_count": duplicate["chunk_count"],
        }
    try:
        documents = _extract_document(filename, data)
        file_path.write_bytes(data)
        return _index_source(filename, source_id, documents, digest, str(file_path))
    except Exception as exc:
        save_knowledge_document(
            source_id,
            filename,
            str(file_path),
            digest,
            0,
            "error",
            str(exc),
            embedding_profile=_embedding_profile(),
        )
        if isinstance(exc, KnowledgeIndexingError):
            raise
        log_activity("Knowledge extraction failed", f"{filename}: {type(exc).__name__}: {exc}")
        raise KnowledgeIndexingError(f"Could not process {filename}: {exc}") from exc


def reindex_knowledge_source(source_id: str):
    row = next(
        (item for item in list_knowledge_documents() if item["source_id"] == source_id),
        None,
    )
    if row is None:
        raise ValueError("Knowledge source was not found.")
    if source_id == BUILTIN_SOURCE_ID:
        documents = [
            _document(item["text"], item["metadata"]) for item in course_documents()
        ]
        return _index_source(
            "Provided Codenixia course catalog",
            BUILTIN_SOURCE_ID,
            documents,
            _hash_documents(documents),
        )
    path = Path(row["file_path"]) if row["file_path"] else None
    if not path or not path.exists() or path.resolve().parent != document_directory().resolve():
        raise KnowledgeIndexingError(f"The stored file for {row['name']} is missing.")
    return ingest_uploaded_document(row["name"], path.read_bytes(), force=True)


def delete_knowledge_source(source_id: str):
    row = next(
        (item for item in list_knowledge_documents() if item["source_id"] == source_id),
        None,
    )
    if row is None:
        raise ValueError("Knowledge source was not found.")
    if source_id == BUILTIN_SOURCE_ID:
        raise ValueError("The built-in course catalog cannot be deleted.")
    try:
        from chromadb import PersistentClient

        directory = chroma_directory()
        if directory.exists():
            client = PersistentClient(path=str(directory))
            for item in client.list_collections():
                name = item if isinstance(item, str) else item.name
                if name.startswith(f"{COLLECTION_NAME}_"):
                    client.get_collection(name=name).delete(
                        where={"source_id": source_id}
                    )
    except Exception as exc:
        log_activity("Knowledge deletion failed", f"{row['name']}: {type(exc).__name__}: {exc}")
        raise KnowledgeIndexingError(f"Could not remove {row['name']} from the vector index: {exc}") from exc
    file_path = Path(row["file_path"]) if row["file_path"] else None
    if file_path and file_path.exists() and file_path.resolve().parent == document_directory().resolve():
        file_path.unlink()
    delete_knowledge_document_record(source_id)


def _query_with_history(question: str, history=None) -> str:
    for message in reversed((history or [])[-8:]):
        if message.get("role") in {"user", "assistant"}:
            course = find_course_name(str(message.get("content", "")))
            if course and not find_course_name(question):
                return f"{course}. {question}"
    return question


def _local_retrieval(query: str, history=None):
    documents = [
        _document(item["text"], item["metadata"]) for item in course_documents()
    ]
    for row in list_knowledge_documents():
        if row["source_id"] == BUILTIN_SOURCE_ID or row["status"] not in {"indexed", "pending"}:
            continue
        path = Path(row["file_path"]) if row["file_path"] else None
        if not path or not path.exists() or path.resolve().parent != document_directory().resolve():
            continue
        try:
            documents.extend(_extract_document(row["name"], path.read_bytes()))
        except Exception as exc:
            log_activity(
                "Knowledge retrieval skipped",
                f"{row['name']}: {type(exc).__name__}: {exc}",
            )
    query = _query_with_history(query, history)
    course_names = find_course_names(query)
    discovery_query = _is_course_discovery_query(query)
    if discovery_query and not course_names:
        return [
            _document(item["text"], item["metadata"])
            for item in course_documents()
            if item["metadata"].get("category") == "Course overview"
        ]
    if len(course_names) > 1 and re.search(r"\b(compare|difference|vs\.?|versus)\b", query, re.I):
        comparison_chunks = _split_documents(documents)
        for chunk in comparison_chunks:
            if not chunk.metadata.get("course"):
                matched_courses = find_course_names(chunk.page_content)
                if len(matched_courses) == 1:
                    chunk.metadata["course"] = matched_courses[0]
        return [
            chunk for chunk in comparison_chunks
            if chunk.metadata.get("course") in course_names
        ]
    if (
        not course_names
        and re.search(
            r"\b(course|fees?|price|duration|syllabus|modules?|curriculum)\b",
            query,
            re.IGNORECASE,
        )
        and not discovery_query
    ):
        return []
    chunks = _split_documents(documents)
    for chunk in chunks:
        if not chunk.metadata.get("course"):
            matched_courses = find_course_names(chunk.page_content)
            if len(matched_courses) == 1:
                chunk.metadata["course"] = matched_courses[0]
    course = find_course_name(query)
    if course and re.search(
        r"\b(all|complete|full|every|modules?|syllabus|curriculum|topics?|learn|teach|cover)\b",
        query,
        re.IGNORECASE,
    ):
        return [
            chunk for chunk in chunks
            if chunk.metadata.get("course") == course
        ]
    expanded_query = _expanded_search_query(query)
    query_terms = {
        term
        for term in re.findall(r"\w+", expanded_query.casefold(), flags=re.UNICODE)
        if len(term) > 2
    }
    if not query_terms:
        return []
    scored = []
    for document in chunks:
        content_terms = set(
            re.findall(r"\w+", document.page_content.casefold(), flags=re.UNICODE)
        )
        overlap = len(query_terms & content_terms)
        if overlap:
            metadata = dict(document.metadata)
            metadata.setdefault("source_name", metadata.get("source", "Course document"))
            scored.append((overlap / len(query_terms), document.page_content, metadata))
    scored.sort(key=lambda result: result[0], reverse=True)
    selected = [
        item for item in scored
        if item[0] >= 0.18 and (not course or item[2].get("course") in {course, "General"})
    ][:5]
    return [
        _document(text, metadata) for _, text, metadata in selected
    ]


def retrieve_course_context(question: str, history=None):
    query = _query_with_history(question, history)
    try:
        ensure_builtin_catalog_indexed()
        embeddings = _get_embeddings()
        if embeddings is None:
            return _local_retrieval(question, history)
        store = _get_vector_store()
        course_names = find_course_names(query)
        discovery_query = _is_course_discovery_query(query)
        if discovery_query and not course_names:
            documents = store.similarity_search(
                query,
                k=len(course_documents()),
                filter={"category": "Course overview"},
            )
            indexed_sources = {
                item["source_id"]
                for item in list_knowledge_documents()
                if item["status"] == "indexed"
            }
            return [
                document
                for document in documents
                if document.metadata.get("source_id") in indexed_sources
            ]
        if len(course_names) > 1 and re.search(
            r"\b(compare|difference|vs\.?|versus)\b", query, re.IGNORECASE
        ):
            documents = []
            for matched_course in course_names:
                documents.extend(
                    store.similarity_search(
                        query,
                        k=16,
                        filter={"course": matched_course},
                    )
                )
            indexed_sources = {
                item["source_id"]
                for item in list_knowledge_documents()
                if item["status"] == "indexed"
            }
            return [
                document
                for document in documents
                if document.metadata.get("source_id") in indexed_sources
                and document.metadata.get("course") in course_names
            ]
        course = find_course_name(query)
        if course and re.search(
            r"\b(all|complete|full|every|modules?|syllabus|curriculum|topics?|learn|teach|cover)\b",
            question,
            flags=re.IGNORECASE,
        ):
            documents = store.similarity_search(
                query,
                k=24,
                filter={"course": course},
            )
            indexed_sources = {
                item["source_id"]
                for item in list_knowledge_documents()
                if item["status"] == "indexed"
            }
            return [
                document
                for document in documents
                if document.metadata.get("source_id") in indexed_sources
            ]
        matches = store.similarity_search_with_relevance_scores(query, k=6)
        indexed_sources = {
            item["source_id"]
            for item in list_knowledge_documents()
            if item["status"] == "indexed"
        }
        documents = [
            document
            for document, score in matches
            if score >= 0.2
            and document.metadata.get("source_id") in indexed_sources
            and (not course or document.metadata.get("course") in {course, "General", None})
        ]
        return documents
    except KnowledgeIndexingError:
        raise
    except Exception as exc:
        logger.exception("Course knowledge retrieval failed.")
        raise KnowledgeIndexingError(f"Course knowledge retrieval failed: {exc}") from exc


def get_vector_index_status():
    directory = chroma_directory()
    profile = _embedding_profile()
    if not directory.exists():
        return {
            "persistent": False,
            "chunks": 0,
            "embedding_profile": profile,
        }
    try:
        from chromadb import PersistentClient

        client = PersistentClient(path=str(directory))
        collection = client.get_or_create_collection(_collection_name())
        return {
            "persistent": True,
            "chunks": collection.count(),
            "embedding_profile": profile,
        }
    except Exception as exc:
        logger.exception("Could not read the ChromaDB collection status.")
        raise KnowledgeIndexingError(f"Could not read ChromaDB status: {exc}") from exc
