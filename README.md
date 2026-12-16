# Weather Intelligence & Travel Assistant

**An AI-Powered Weather Forecasting and Travel Recommendation System**

A Python-based intelligent assistant that combines real-time weather data, Generative AI, and automated email reporting to deliver personalized weather insights and practical travel recommendations.

## Overview

Weather Intelligence & Travel Assistant is designed to help users make informed travel decisions through accurate weather information and AI-generated guidance.

The application retrieves weather forecasts using the Open-Meteo API, processes the information using Groq AI, and delivers professional weather briefing reports through Gmail.

## Key Features

- **Real-Time Weather Monitoring** – Retrieves current weather conditions for a selected location.
- **Daily Weather Forecasting** – Provides temperature, rainfall, humidity, and wind information.
- **12-Hour Forecast Analysis** – Displays upcoming hourly weather conditions.
- **AI-Powered Travel Recommendations** – Generates contextual travel guidance using Groq AI.
- **Automated Email Reporting** – Sends professionally formatted HTML weather reports.
- **Scheduled Weather Updates** – Supports automatic daily report delivery.
- **Location-Based Forecasting** – Provides weather information using geographical coordinates.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Groq AI | AI-powered recommendations |
| Open-Meteo API | Weather data retrieval |
| Gmail SMTP | Email report delivery |
| Requests | API communication |
| HTML & CSS | Professional email formatting |

## Project Structure

```text
WeatherAgent/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .env
```

## Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/sivacodes-dev/WeatherAgent.git
cd WeatherAgent
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Activate the Environment

```bash
.venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure API Credentials

Create a `.env` file in the project directory:

```env
GROQ_API_KEY=your_groq_api_key
GMAIL_ADDRESS=your_gmail_address
GMAIL_APP_PASSWORD=your_gmail_app_password
```

Keep your credentials private. Never upload the `.env` file to GitHub.

### 6. Run the Application

```bash
python app.py
```

## Application Workflow

1. Configure the location and API credentials.
2. Retrieve weather information from Open-Meteo.
3. Process weather data using Groq AI.
4. Generate personalized travel recommendations.
5. Create a professional HTML weather report.
6. Deliver the report through Gmail.
7. Schedule automated daily updates.

## Security

- Environment variables for sensitive credentials.
- `.gitignore` protection for secret files.
- Secure Gmail application password configuration.

## Developer

**Sivashanmuganathan V**

GitHub: [@sivacodes-dev](https://github.com/sivacodes-dev)

## License

Developed for educational and personal project purposes.
