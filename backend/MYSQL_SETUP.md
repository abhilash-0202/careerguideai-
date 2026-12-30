# CareerGuide — MySQL setup

CareerGuide uses **MySQL** as its persistent relational database. SQLite is not used by the application.

## 1. Create the database

Open MySQL Workbench and run `backend/setup_mysql.sql`.

The default database name is `cts_careerguide`.

## 2. Configure the backend

Copy `backend/.env.example` to `backend/.env` and set your MySQL password:

```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/cts_careerguide
```

If the password contains `@`, `:`, `/`, `#`, `%`, or other URL-reserved characters, URL-encode it.

## 3. Start the backend

From the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

On startup the terminal should show:

```text
[CareerGuide] Database backend: MySQL (PyMySQL)
```

The application automatically creates its SQLAlchemy tables in MySQL.

## 4. Verify the database

In MySQL Workbench:

```sql
USE cts_careerguide;
SHOW TABLES;
```

You should see the CareerGuide application tables, including users, user_profiles, chat_sessions, chat_messages and careers.

## 5. Deployment

For Render or another hosting provider, set the `DATABASE_URL` environment variable to the connection string of your externally managed MySQL database. The project no longer creates or provisions a PostgreSQL database.
