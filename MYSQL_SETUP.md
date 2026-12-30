# CareerGuide — MySQL setup

The final project is configured to use **MySQL** as the persistent relational database. SQLAlchemy creates the application tables on backend startup.

## 1. Create the database

Open MySQL Workbench and run:

```sql
CREATE DATABASE IF NOT EXISTS careerguide CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 2. Configure the backend

Copy `backend/.env.example` to `backend/.env` and replace `YOUR_MYSQL_PASSWORD` with your local MySQL password:

```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/careerguide
```

If the MySQL password contains characters such as `@`, `:`, `/`, or `#`, URL-encode the password.

## 3. Install dependencies

From `backend`:

```powershell
pip install -r requirements.txt
```

## 4. Start the backend

```powershell
uvicorn app.main:app --reload
```

On first startup SQLAlchemy creates the tables and seeds the structured career knowledge into the `careers` table.

## 5. What is stored in MySQL

- `users` — account credentials and authentication token
- `user_profiles` — department, skills, interests, roadmap state and saved careers
- `chat_sessions` — recent chats and pinned state
- `chat_messages` — individual conversation messages
- `careers` — structured career dataset/knowledge used by the matching layer

The matching service remains deterministic and profile-driven: department/branch, confirmed skills and areas of interest are the evidence used to rank careers. Career goals are not required by the CTS NPN profile use case.

## 6. Important

Do not commit `backend/.env` or real database passwords to GitHub. The repository should contain `.env.example` only.
