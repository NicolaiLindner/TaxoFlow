# GitHub Setup Anleitung

## 1. Repository auf GitHub erstellen

1. Gehe zu https://github.com/new
2. Repository Name: z.B. `taxonomy_classifier` oder `TaxoFlow`
3. Beschreibung: "Hierarchical taxonomy classification system with RAG few-shot learning"
4. **WICHTIG**: Repository als **PRIVATE** oder **PUBLIC** erstellen (je nach Bedarf)
5. **NICHT** "Add a README file" oder andere Optionen auswählen (wir haben schon alles)
6. Klicke auf "Create repository"

## 2. Lokales Git Repository initialisieren

```bash
# Git initialisieren (falls noch nicht geschehen)
git init

# Alle Dateien hinzufügen
git add .

# Erster Commit
git commit -m "Initial commit: TaxoFlow MVP - Hierarchical taxonomy classifier"

# GitHub Remote hinzufügen (ersetze USERNAME und REPO_NAME)
git remote add origin https://github.com/USERNAME/REPO_NAME.git

# Oder mit SSH (wenn du SSH-Keys eingerichtet hast):
# git remote add origin git@github.com:USERNAME/REPO_NAME.git

# Branch auf 'main' umbenennen (falls nötig)
git branch -M main

# Auf GitHub pushen
git push -u origin main
```

## 3. Wichtige Hinweise

### Was wird NICHT hochgeladen (wegen .gitignore):

- `.env` Datei (enthält deine Datenbank-Credentials!)
- Lokale CSV-Dateien (außer Examples)
- `__pycache__` Verzeichnisse
- Virtual Environment (`.venv/`)

### Was WIRD hochgeladen:

- ✅ Alle Python-Quellcode (`src/`)
- ✅ Scripts (`scripts/`)
- ✅ Config-Templates (`configs/*_example.json`, `configs/*_food.json`)
- ✅ Dokumentation (`README.md`, `QUICKSTART.md`, etc.)
- ✅ `requirements.txt`
- ✅ `.gitignore`

## 4. Erste Schritte für andere Entwickler

Andere können das Projekt klonen und einrichten:

```bash
# Repository klonen
git clone https://github.com/USERNAME/REPO_NAME.git
cd REPO_NAME

# Virtual Environment erstellen
python -m venv .venv
.venv\Scripts\activate  # Windows
# oder: source .venv/bin/activate  # Linux/Mac

# Dependencies installieren
pip install -r requirements.txt

# .env Datei erstellen (siehe .env.example oder Dokumentation)
cp .env.example .env
# Dann .env bearbeiten mit eigenen Credentials
```

## 5. GitHub Actions / CI/CD (Optional)

Falls du später GitHub Actions für Tests oder Deployment hinzufügen möchtest, erstelle:
- `.github/workflows/` Verzeichnis
- Workflow-Dateien für Python-Tests, etc.
