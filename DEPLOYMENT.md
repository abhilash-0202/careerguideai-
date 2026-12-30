# CareerGuide deployment

## Architecture

- Frontend: React + Vite -> Render Static Site
- Backend: FastAPI -> Render Web Service
- Database: MySQL (PyMySQL)
- AI: Groq
- Career grounding: 733-record structured career knowledge base, seeded into the application database
- External vector database: not required

The database stores accounts, profiles, chat sessions, chat messages, and career records. The bundled JSON dataset is used as the seed source for the `careers` table.

## Local testing

1. Create `backend/.env` from `backend/.env.example`.
2. Set your own `GROQ_API_KEY`.
3. Use the MySQL `DATABASE_URL` from `backend/.env.example` for local testing.
4. Start the backend with `uvicorn app.main:app --reload`.
5. Create `frontend/.env` from `frontend/.env.example` and set `VITE_API_BASE_URL=http://127.0.0.1:8000`.
6. Start the frontend with `npm run dev`.

On first backend startup, the 733 career records are seeded into the local database.

## Render deployment

Create a Render Blueprint from this repository. The included `render.yaml` provisions the FastAPI service and frontend static site. Set `DATABASE_URL` to your externally managed MySQL connection string.

Set the secret `GROQ_API_KEY` in Render. `DATABASE_URL` is supplied by external MySQL. No Qdrant or embedding credentials are needed.

After deployment, set the backend `CORS_ORIGINS` value to the exact frontend URL if it differs from the value in `render.yaml`.

## Career coverage

The dataset covers technology, data, AI, cybersecurity, cloud, design, product, marketing, finance, banking, healthcare, medicine, law, education, government, engineering, architecture, environment, agriculture, sports, cricket, music, dance, theatre, film, writing, fashion, art, photography, hospitality, psychology, aviation, logistics, entrepreneurship, nonprofit work, gaming and skilled trades. It is broad rather than literally exhaustive of every occupation worldwide.
