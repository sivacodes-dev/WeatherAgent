# 🌦️ Weather Travel Assistant

An AI-powered Weather Travel Assistant that provides weather updates, travel recommendations, and automated email reports using Groq AI and Open-Meteo.

## 🚀 Features

- 🌍 Fetch real-time weather information.
- 🌡️ Display current weather conditions.
- 📅 Generate daily weather forecasts.
- 🕒 Provide the next 12 hours of weather information.
- 🤖 Generate AI-powered travel recommendations using Groq.
- 📧 Send professional weather reports through Gmail.
- ⏰ Schedule automatic daily weather reports.
- 📍 Support location-based weather information.

## 🛠️ Technologies Used

- Python
- Groq AI
- Open-Meteo API
- Gmail SMTP
- Requests
- Python Schedule / Scheduler
- HTML Email Templates

## 📁 Project Structure

```text
WeatherAgent/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .env
```

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/sivacodes-dev/WeatherAgent.git
cd WeatherAgent
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project folder:

```env
GROQ_API_KEY=your_groq_api_key
GMAIL_ADDRESS=your_gmail_address
GMAIL_APP_PASSWORD=your_gmail_app_password
```

Never upload your `.env` file to GitHub.

### 6. Run the application

```bash
python app.py
```

## 🔐 Security

- API keys are stored in environment variables.
- Gmail credentials are not committed to GitHub.
- The `.gitignore` file excludes sensitive files.

## 👨‍💻 Developer

**Sivashanmuganathan V**

GitHub: https://github.com/sivacodes-dev

## 📄 License

This project is available for educational and personal use.
