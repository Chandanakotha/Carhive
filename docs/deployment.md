# Deployment

## API (Render)

1. Create a **Web Service** from this repository.
2. Root directory: `backend`
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Environment variables:

| Name | Value |
| --- | --- |
| `SQLALCHEMY_DATABASE_URI` | The PostgreSQL link from your database provider |
| `SECRET_KEY` | A long random text (see `backend/.env.example`) |
| `BACKEND_CORS_ORIGINS` | The website address, such as `https://carhivee.netlify.app` |

The tables and the sample cars are created at the first start.

Without `SQLALCHEMY_DATABASE_URI` the API uses a local SQLite file. That is enough for a
demo, but on Render's free plan the file is cleared at every restart.

## Website (Netlify)

1. Create a site from this repository.
2. Publish directory: `frontend`. There is no build command.
3. If the API has another address, change it in `frontend/js/config.js`.
