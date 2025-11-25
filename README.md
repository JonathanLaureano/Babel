# Babel

**Babel** is a comprehensive platform for automated novel translation and reading. It combines a powerful AI-driven translation engine with a clean, distraction-free reader experience.

## 📸 Gallery

````carousel
![Home Page](Docs/images/home_page_1764040507852.png)
<!-- slide -->
![Login Page](Docs/images/login_page_1764040514044.png)
<!-- slide -->
![Admin Dashboard](Docs/images/admin_dashboard_1764040538124.png)
<!-- slide -->
![Library View](Docs/images/library_view_1764040600272.png)
<!-- slide -->
![Reader View](Docs/images/reader_view_1764040663558.png)
````

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Google Gemini API Key

### Installation

1. **Backend Setup**
   ```bash
   cd Backend/babelLibrary
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   # Configure .env with GEMINI_API_KEY
   python manage.py migrate
   python manage.py runserver
   ```

2. **Frontend Setup**
   ```bash
   cd Frontend/babelUI
   npm install
   npm start
   ```

3. **Access**
   - Frontend: `http://localhost:4200`
   - Backend API: `http://localhost:8000`

## 📚 Documentation

We have consolidated our documentation into 4 key guides:

- **[SETUP.md](Docs/SETUP.md)**: Detailed installation and configuration instructions.
- **[FEATURES.md](Docs/FEATURES.md)**: User guide for Translator, Library, Reader, and more.
- **[ARCHITECTURE.md](Docs/ARCHITECTURE.md)**: System design, data models, and implementation details.
- **[API_GUIDE.md](Docs/API_GUIDE.md)**: API reference and testing guide.

## ✨ Key Features

- **AI Translation**: Automated translation using Google Gemini Pro.
- **Prompt Dictionary**: Ensure consistent terminology across chapters.
- **Library Management**: Organize and track your novel collection.
- **Distraction-Free Reader**: Optimized for long reading sessions.
- **User Profiles**: Bookmarks, reading history, and settings.
