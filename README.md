# AI Powered Semantic Text Analysis and Intelligent Search System

A Streamlit document search application using a shared NLTK preprocessing
pipeline, scikit-learn TF-IDF vectors, cosine similarity, and SQLite.

## Features

- Search documents with natural-language queries and relevance thresholds.
- View ranked scores, matching terms, snippets, and full document contents.
- Add, edit, categorize, delete, or upload `.txt`, `.pdf`, and `.docx` files.
- Collect thumbs-up/down feedback, recent search history, and popular terms.
- Start with 12 sample documents spanning NLP, databases, careers, networking,
  security, education, cloud computing, and data analysis.

## Project layout

```text
app.py
pages/
  1_Search.py
  2_Admin.py
  3_Analytics.py
src/
  db.py
  indexer.py
  preprocess.py
  search.py
data/
  sample_docs.csv
tests/
  test_search.py
```

## A. Set up in VS Code

1. Install Python 3.10 to 3.13 and open this project folder in VS Code. This
   pinned dependency set may need newer compatible package pins for Python 3.14
   or later.
2. Open **Terminal → New Terminal** and create a virtual environment:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   On macOS/Linux, activate with `source .venv/bin/activate`.
3. In VS Code, use **Python: Select Interpreter** and choose the interpreter
   inside `.venv`.
4. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
5. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, then
   replace the example password with a private password.
6. Run the app:

   ```powershell
   streamlit run app.py
   ```

   Streamlit opens the app in your browser. The **Search**, **Admin**, and
   **Analytics** pages are available from the navigation menu.

Run the tests with:

```powershell
pytest
```

The NLTK preprocessing module downloads `punkt`, `punkt_tab`, `stopwords`, and
`wordnet` automatically when they are missing. The first run therefore needs
network access to the NLTK data host.

## B. Push to a public GitHub repository

Create an empty public repository on GitHub, then run these commands from the
project directory (replace the URL with your repository URL):

```powershell
git init
git add .
git commit -m "Build semantic document search app"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

The `.gitignore` excludes the local database, virtual environment, and real
Streamlit secrets. Do not commit `.streamlit/secrets.toml`.

## C. Deploy to Streamlit Community Cloud

1. Push the project to a GitHub repository.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/).
3. Select **New app**, then choose the repository and branch.
4. Set the main file path to `app.py` and select Python 3.11 (or another
   supported version from the range above).
5. In **Advanced settings / Secrets**, add:

   ```toml
   admin_password = "use-a-strong-private-password"
   ```

6. Select **Deploy** and wait for the build to complete.

The database is stored in `data/semantic_search.db`. Streamlit Community Cloud
uses an ephemeral filesystem: database changes may be lost when the app is
restarted, redeployed, or moved to another instance. The app creates its SQLite
database and loads the sample CSV when the database file is missing. For
persistent production data, use a hosted database service rather than the
local SQLite file.

## D. Troubleshooting

- **NLTK data errors:** Confirm the deployed environment can access the network.
  The app downloads `punkt`, `punkt_tab`, `stopwords`, and `wordnet` on startup.
  If outbound downloads are blocked, provision those corpora in the deployment
  image and set `NLTK_DATA` to their location.
- **Module not found:** Activate the project virtual environment, then run
  `python -m pip install -r requirements.txt`. In VS Code, reselect `.venv` via
  **Python: Select Interpreter**.
- **Secrets errors or missing Admin access:** Locally, create
  `.streamlit/secrets.toml` from the example. In Community Cloud, add the
  `admin_password` key in the app's Secrets settings and redeploy/restart.
- **PDF has no extracted text:** Scanned/image-only PDFs need OCR; this app
  extracts embedded text only.
- **Changes or documents disappeared after deployment:** This is expected with
  the ephemeral Community Cloud filesystem. Keep source documents in the
  committed sample CSV or connect a persistent external database.
