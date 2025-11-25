# Babel Setup Guide

## Prerequisites
- Python 3.10+
- Node.js 18+
- Google Gemini API Key
- (Optional) FlareSolverr for advanced scraping

## 1. Environment Setup

### Backend
1. Navigate to `Backend/babelLibrary`:
   ```bash
   cd Backend/babelLibrary
   ```
2. Create and activate virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure `.env`:
   Create a `.env` file in `Backend/babelLibrary` with:
   ```env
   GEMINI_API_KEY=your_api_key_here
   SECRET_KEY=your_django_secret_key
   DEBUG=True
   FLARESOLVERR_URL=http://localhost:8191/v1
   ```

### Frontend
1. Navigate to `Frontend/babelUI`:
   ```bash
   cd Frontend/babelUI
   ```
2. Install dependencies:
   ```bash
   npm install
   ```

## 2. Running the Application

### Start Backend
```bash
cd Backend/babelLibrary
source venv/bin/activate
python manage.py migrate
python manage.py runserver
```
Backend runs at `http://localhost:8000`.

### Start Frontend
```bash
cd Frontend/babelUI
npm start
```
Frontend runs at `http://localhost:4200`.

## 3. FlareSolverr (Optional)
For sites with Cloudflare protection, run FlareSolverr:
```bash
docker run -d \
  --name=flaresolverr \
  -p 8191:8191 \
  -e LOG_LEVEL=info \
  ghcr.io/flaresolverr/flaresolverr:latest
```
