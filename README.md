# ReconWare — AI Malware Analysis Platform

Binary malware classification + deep-dive AI agent for security analysts.

## Quick Start

```bash
# 1. Install Python deps
pip install -r requirements.txt

# 2. Train ML models (takes 1-4 hours depending on GPU)
python ml/train.py --dataset ./maldeb-dataset --epochs 20

# 3. Start services with Docker Compose
cp .env.example .env  # fill in your values
cd docker && docker-compose up -d

# 4. Run DB migrations
export FLASK_APP=backend/app.py
flask db init && flask db migrate && flask db upgrade

# 5. Start frontend dev server
cd frontend && npm install && npm run dev

# 6. (Optional) Start Telegram bot
python telegram_bot/bot.py
```

## Architecture

- **ML:** TensorFlow (CustomCNN, ResNet50, EfficientNetB0) — binary visualization
- **Backend:** Flask + PostgreSQL + Azure Blob Storage
- **Agent:** Ollama llama3.2 + static analysis tools
- **Frontend:** React + TailwindCSS dark dashboard
- **Bot:** Telegram notifications + query interface
- **Deploy:** Azure Container Apps

## Dataset

MalDeb: 10,424 Benign + 10,424 Malicious binary visualization images.
Split: 70% train / 15% val / 15% test (stratified).
- [MalDeb Dataset - Kaggle](https://www.kaggle.com/datasets/saquib7hussain/maldeb-dataset)
