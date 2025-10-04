# MongoDB to Supabase Migration Script

This script migrates data from MongoDB to Supabase.

## Setup

1. Clone this repository

2. Create and activate a virtual environment (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy the environment template:
   ```bash
   cp .env.example .env
   ```

5. Edit `.env` and fill in your actual credentials:
   - `SUPA_KEY`: Your Supabase anon key (or service role key for migration)
   - `SUPA_URL`: Your Supabase project URL
   - `SUPA_USER_ID`: Your user ID
   - `MONGO_URI`: Your MongoDB connection string
   - `CERT_FILE_PATH`: Path to your MongoDB X.509 certificate (optional)

5. Place your MongoDB X.509 certificate file in the project root (or update the path in `.env`)

## Usage

```bash
python3 main.py migrate "Your migration description"
```

## Security Notes

- Never commit the `.env` file to version control
- Use service role keys for data migration (not anon keys)
- Keep your MongoDB certificates secure and never commit them