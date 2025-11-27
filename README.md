

### Step 1: Backend Setup
**Terminal 1:**
```powershell
# 1. Create Virtual Environment
python -m venv .venv

# 2. Activate it
.\.venv\Scripts\Activate

# 3. Install Dependencies
pip install -r requirements.txt

# 4. Run Backend
python -m backend.main
```
*Keep this terminal running.*

### Step 2: Frontend Setup
**Terminal 2:**
```powershell
cd Frontend

# 1. Install Dependencies
npm install

# 2. Run Frontend
npm run dev
```
*Keep this terminal running.*

### Step 3: Background Services
**Terminal 3 (Redis):**
*If installed as a service, skip this. If not:*
```powershell
& "C:\Program Files\Redis\redis-server.exe"
```

**Terminal 4 (MailHog):**
```powershell
.\mailhog.exe
```
*Open http://localhost:8025 to show the empty inbox.*

### Step 4: Celery (Background Jobs)
**Terminal 5:**
```powershell
.\.venv\Scripts\Activate

# Run Worker
celery -A backend.workers.celery worker --loglevel=info --pool=solo
```

---

python -m backend.demo_jobs(use this for automatic appointment mail).

