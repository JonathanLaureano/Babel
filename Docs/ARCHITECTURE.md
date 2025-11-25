# Babel Architecture

## System Overview
Babel is a full-stack application designed for automated novel translation and reading.

### Tech Stack
- **Backend**: Django (Python), Django REST Framework
- **Frontend**: Angular (TypeScript), TailwindCSS (via custom CSS)
- **Database**: SQLite (Dev) / PostgreSQL (Prod)
- **AI Engine**: Google Gemini API
- **Scraping**: BeautifulSoup4, FlareSolverr

## Data Models

### Translator App
- **TranslationJob**: Manages the lifecycle of a translation task.
- **TranslatedChapterCache**: Stores intermediate translation results before import.

### Library App
- **Series**: Represents a novel.
- **Chapter**: Individual chapters of a series.
- **Genre**: Categories for series.
- **SeriesGenre**: Many-to-many link between Series and Genre.

### User App
- **User**: Custom user model.
- **ReadingHistory**: Tracks user progress.
- **Bookmark**: User saved series.

## Translation Pipeline
1. **Scrape**: Extract raw Korean text from source URL.
2. **Translate**: Use Gemini Pro to translate to English, applying Prompt Dictionary.
3. **Polish**: Use Gemini Pro to refine prose and fix grammar.
4. **Cache**: Store results in `TranslatedChapterCache`.
5. **Import**: User approves and moves data to `Series`/`Chapter` tables.

## Frontend Architecture
- **Admin Module**: specialized for staff/translators.
- **Public Module**: Library and Reader views.
- **Shared Module**: Reusable components (UI kit).
