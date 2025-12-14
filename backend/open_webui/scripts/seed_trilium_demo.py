#!/usr/bin/env python3
"""
Seed TriliumNext-style Demo Data for BookView Testing

This script creates hierarchical page structure:
1. "Trilium Demo" parent page with sub-pages (Inbox, Formatting, Journal, Tech, etc.)
2. "My Journal" parent page with dated entries (2025 > December > Days)

Usage (run inside container with app context):
    cd /app/backend && python3 -c "from open_webui.scripts.seed_trilium_demo import main; main()"

Or via Docker:
    docker exec open-webui bash -c "cd /app/backend && python3 -c \"from open_webui.scripts.seed_trilium_demo import main; main()\""
"""

import uuid
import time


def generate_id() -> str:
    """Generate UUID for new records"""
    return str(uuid.uuid4())


def now() -> int:
    """Current timestamp in seconds"""
    return int(time.time())


def create_page_with_children(
    db,
    NotePage,
    NotePageBranch,
    NotePageContent,
    section_id: str,
    parent_id: str | None,
    title: str,
    icon: str,
    content: str = "",
    page_type: str = "text",
    children: list = None,
    position: int = 0,
    created_by: str = None,
) -> str:
    """
    Create a page with optional children recursively.
    """
    timestamp = now()
    page_id = generate_id()

    # Create page
    page = NotePage(
        id=page_id,
        title=title,
        type=page_type,
        mime="text/html",
        icon=icon,
        is_protected=False,
        is_deleted=False,
        is_pinned=False,
        created_by=created_by,
        created_at=timestamp,
        updated_at=timestamp,
    )
    db.add(page)

    # Create branch (links page to section/parent)
    branch = NotePageBranch(
        id=generate_id(),
        page_id=page_id,
        section_id=section_id,
        parent_id=parent_id,
        prefix=None,
        position=position,
        is_expanded=True,
        created_at=timestamp,
        updated_at=timestamp,
    )
    db.add(branch)

    # Create content
    if content:
        page_content = NotePageContent(
            id=generate_id(),
            page_id=page_id,
            content_html=f"<p>{content}</p>",
            content_md=content,
            search_text=content,
            created_at=timestamp,
        )
        db.add(page_content)

    # Create children recursively
    if children:
        for i, child in enumerate(children):
            create_page_with_children(
                db=db,
                NotePage=NotePage,
                NotePageBranch=NotePageBranch,
                NotePageContent=NotePageContent,
                section_id=section_id,
                parent_id=page_id,
                title=child.get("title", f"Child {i+1}"),
                icon=child.get("icon", "📄"),
                content=child.get("content", ""),
                page_type=child.get("type", "text"),
                children=child.get("children"),
                position=i,
                created_by=created_by,
            )

    return page_id


def get_trilium_demo_structure():
    """Get TriliumNext Demo structure definition."""
    return {
        "title": "Trilium Demo",
        "icon": "🌳",
        "content": "Welcome to TriliumNext-style demo! This is a parent page with multiple sub-pages. Click on any child to view its content.",
        "children": [
            {
                "title": "Inbox",
                "icon": "📥",
                "content": "Quick capture inbox for new notes and ideas.",
            },
            {
                "title": "Formatting examples",
                "icon": "📝",
                "content": "Examples of different formatting options available.",
                "children": [
                    {
                        "title": "Basic examples",
                        "icon": "✏️",
                        "content": "# Heading 1\n## Heading 2\n### Heading 3\n\n**Bold text** and *italic text*\n\n- Bullet point 1\n- Bullet point 2\n- Bullet point 3",
                    },
                    {
                        "title": "Advanced formatting",
                        "icon": "🎨",
                        "content": "Tables, images, and advanced formatting examples.",
                    },
                    {
                        "title": "Code blocks",
                        "icon": "💻",
                        "content": "```python\ndef hello():\n    print('Hello World!')\n```",
                        "type": "code",
                    },
                ],
            },
            {
                "title": "Tech",
                "icon": "💻",
                "content": "Technology and programming notes.",
                "children": [
                    {
                        "title": "Programming",
                        "icon": "👨‍💻",
                        "content": "Programming languages, frameworks, and patterns.",
                        "children": [
                            {"title": "Python", "icon": "🐍", "content": "Python programming notes."},
                            {"title": "JavaScript", "icon": "📜", "content": "JavaScript and TypeScript notes."},
                            {"title": "Svelte", "icon": "🔥", "content": "Svelte framework notes."},
                        ],
                    },
                    {
                        "title": "DevOps",
                        "icon": "🔧",
                        "content": "DevOps, CI/CD, and infrastructure.",
                        "children": [
                            {"title": "Docker", "icon": "🐳", "content": "Docker containerization notes."},
                            {"title": "Kubernetes", "icon": "☸️", "content": "Kubernetes orchestration notes."},
                        ],
                    },
                ],
            },
            {
                "title": "Note Types",
                "icon": "📋",
                "content": "Different types of notes available in TriliumNext.",
                "children": [
                    {"title": "Text Note", "icon": "📝", "content": "Standard text note with rich formatting."},
                    {"title": "Code Note", "icon": "💻", "content": "// Code note example\nconsole.log('Hello!');", "type": "code"},
                    {"title": "Canvas", "icon": "🎨", "content": "Canvas for drawing and diagrams.", "type": "canvas"},
                    {"title": "Mind Map", "icon": "🧠", "content": "Mind map for brainstorming.", "type": "mindmap"},
                ],
            },
            {
                "title": "Books",
                "icon": "📚",
                "content": "Book notes and reading lists.",
                "children": [
                    {"title": "Currently Reading", "icon": "📖", "content": "Books I'm currently reading."},
                    {"title": "Completed", "icon": "✅", "content": "Books I've finished reading."},
                    {"title": "To Read", "icon": "📋", "content": "Books on my reading list."},
                ],
            },
            {
                "title": "Work",
                "icon": "💼",
                "content": "Work-related notes and projects.",
                "children": [
                    {"title": "Projects", "icon": "📊", "content": "Active projects."},
                    {"title": "Meetings", "icon": "📅", "content": "Meeting notes."},
                    {"title": "Tasks", "icon": "✔️", "content": "Task lists and todos."},
                ],
            },
        ],
    }


def get_journal_structure():
    """Get Journal structure definition."""
    return {
        "title": "My Journal",
        "icon": "📔",
        "content": "Personal journal with daily entries organized by year and month.",
        "children": [
            {
                "title": "2025",
                "icon": "📅",
                "content": "Journal entries for 2025.",
                "children": [
                    {
                        "title": "12-December",
                        "icon": "📆",
                        "content": "December 2025 entries.",
                        "children": [
                            {
                                "title": "12-Friday",
                                "icon": "📝",
                                "content": "## Friday, December 12, 2025\n\nToday I worked on the TriliumNext BookView feature. It's a really nice way to organize notes with parent-child relationships.",
                            },
                            {
                                "title": "13-Saturday",
                                "icon": "📝",
                                "content": "## Saturday, December 13, 2025\n\nContinued testing the BookView component. The auto-detection of parent pages works great!",
                            },
                            {
                                "title": "14-Sunday",
                                "icon": "📝",
                                "content": "## Sunday, December 14, 2025\n\nPlanning for the next week's features.",
                            },
                        ],
                    },
                    {
                        "title": "11-November",
                        "icon": "📆",
                        "content": "November 2025 entries.",
                        "children": [
                            {
                                "title": "28-Friday",
                                "icon": "📝",
                                "content": "## Friday, November 28, 2025\n\nThanksgiving weekend! Spent time with family.",
                            },
                            {
                                "title": "29-Saturday",
                                "icon": "📝",
                                "content": "## Saturday, November 29, 2025\n\nBlack Friday shopping and relaxation.",
                            },
                        ],
                    },
                ],
            },
            {
                "title": "2024",
                "icon": "📅",
                "content": "Journal entries for 2024.",
                "children": [
                    {
                        "title": "12-December",
                        "icon": "📆",
                        "content": "December 2024 entries.",
                        "children": [
                            {"title": "31-Tuesday", "icon": "📝", "content": "## Tuesday, December 31, 2024\n\nNew Year's Eve! Looking forward to 2025."},
                            {"title": "25-Wednesday", "icon": "🎄", "content": "## Wednesday, December 25, 2024\n\nMerry Christmas!"},
                        ],
                    },
                ],
            },
        ],
    }


def main():
    """Main entry point - find sections and create demo data."""
    # Import inside main to work with app context
    from open_webui.internal.db import get_db
    from open_webui.models.trilium_notes import (
        NotePage,
        NotePageBranch,
        NotePageContent,
        NoteSection,
        NoteNotebook,
    )
    from open_webui.models.users import User

    print("=" * 60)
    print("TriliumNext Demo Data Seeder")
    print("=" * 60)

    with next(get_db()) as db:
        # Find sections
        sections = db.query(NoteSection).filter(NoteSection.is_deleted == False).all()

        print("\n📂 Available Sections:")
        for s in sections:
            notebook = db.query(NoteNotebook).filter(NoteNotebook.id == s.notebook_id).first()
            nb_title = notebook.title if notebook else "Unknown"
            print(f"  - [{s.id[:8]}...] {nb_title} / {s.title}")

        if not sections:
            print("\n❌ No sections found! Please create a notebook with sections first.")
            return

        # Get first user as owner
        user = db.query(User).first()
        user_id = user.id if user else None
        print(f"\n👤 Using user: {user.name if user else 'Unknown'}")

        # Find sections (use position order)
        sec2 = sections[1] if len(sections) >= 2 else None
        sec3 = sections[2] if len(sections) >= 3 else None

        if sec2:
            print(f"\n🎯 Section 2: {sec2.title}")
            print("📔 Creating Journal Demo...")
            journal_structure = get_journal_structure()
            journal_id = create_page_with_children(
                db=db,
                NotePage=NotePage,
                NotePageBranch=NotePageBranch,
                NotePageContent=NotePageContent,
                section_id=sec2.id,
                parent_id=None,
                title=journal_structure["title"],
                icon=journal_structure["icon"],
                content=journal_structure["content"],
                children=journal_structure["children"],
                position=0,
                created_by=user_id,
            )
            print(f"✅ Created Journal with ID: {journal_id[:8]}...")
        else:
            print("\n⚠️ Section 2 not found, skipping Journal demo")

        if sec3:
            print(f"\n🎯 Section 3: {sec3.title}")
            print("🌳 Creating Trilium Demo...")
            demo_structure = get_trilium_demo_structure()
            demo_id = create_page_with_children(
                db=db,
                NotePage=NotePage,
                NotePageBranch=NotePageBranch,
                NotePageContent=NotePageContent,
                section_id=sec3.id,
                parent_id=None,
                title=demo_structure["title"],
                icon=demo_structure["icon"],
                content=demo_structure["content"],
                children=demo_structure["children"],
                position=0,
                created_by=user_id,
            )
            print(f"✅ Created Trilium Demo with ID: {demo_id[:8]}...")
        else:
            print("\n⚠️ Section 3 not found, skipping Trilium Demo")

        db.commit()

    print("\n" + "=" * 60)
    print("✅ Demo data seeding complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
