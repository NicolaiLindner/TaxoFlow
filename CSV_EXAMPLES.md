# CSV Beispiel-Dateien

## Train-Daten (train_example.csv)

Die Train-CSV enthält:
- `external_key`: Eindeutiger Artikel-Identifikator
- `title`: Produkttitel
- `brand`: Markenname
- `description`: Produktbeschreibung
- `attributes`: Attribute (Semikolon-getrennt)
- `label_code`: Label-Code aus der Taxonomie (für Gold Labels)

**Wichtig**: Die `label_code` Spalte muss exakt mit den Codes aus `taxonomy.json` übereinstimmen.

## Test-Daten

### Ungelabelt (test_example.csv)

Test-CSV ohne Labels - für reine Klassifikation:
- `external_key`: Eindeutiger Artikel-Identifikator
- `title`, `brand`, `description`, `attributes`: Wie Train-Daten
- **Keine** `label_code` Spalte

### Gelabelt (test_example_labeled.csv)

Test-CSV mit Labels - für Evaluation:
- Gleiche Struktur wie Train-Daten
- Enthält `label_code` Spalte für spätere Evaluation

## Verwendung

### 1. Train-Daten importieren:
```bash
python scripts/ingest_train.py \
  --csv train_example.csv \
  --config configs/text_builder_example.json \
  --tenant GLOBAL \
  --dataset food_train_v1 \
  --labelset food_category_v1 \
  --label-column label_code
```

### 2. Test-Daten importieren (ungelabelt):
```bash
python scripts/ingest_test.py \
  --csv test_example.csv \
  --config configs/text_builder_example.json \
  --tenant GLOBAL \
  --dataset food_test_v1
```

### 3. Test-Daten importieren (gelabelt für Evaluation):
```bash
python scripts/ingest_test.py \
  --csv test_example_labeled.csv \
  --config configs/text_builder_example.json \
  --tenant GLOBAL \
  --dataset food_test_v1 \
  --has-labels \
  --labelset food_category_v1 \
  --label-column label_code
```

## Feld-Anpassung

Die CSV-Felder müssen mit deiner `text_builder_config.json` übereinstimmen!

In `configs/text_builder_example.json` sind definiert:
- `title` (required)
- `brand` (optional)
- `description` (optional)
- `attributes` (optional)

Wenn du andere Felder verwendest, passe die Config entsprechend an!
